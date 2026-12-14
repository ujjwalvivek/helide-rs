use std::borrow::Cow;
use std::path::Path;
use std::process::Command;

const MAJOR: &str = env!("CARGO_PKG_VERSION_MAJOR");
const MINOR: &str = env!("CARGO_PKG_VERSION_MINOR");
const PATCH: &str = env!("CARGO_PKG_VERSION_PATCH");

fn main() {
    let git_hash = Command::new("git")
        .args(["rev-parse", "HEAD"])
        .output()
        .ok()
        .filter(|output| output.status.success())
        .and_then(|x| String::from_utf8(x.stdout).ok())
        .or_else(|| option_env!("HELIX_NIX_BUILD_REV").map(|s| s.to_string()));

    let minor = if MINOR.len() == 1 {
        // Print single-digit months in '0M' format
        format!("0{MINOR}")
    } else {
        MINOR.to_string()
    };
    let calver = if PATCH == "0" {
        format!("{MAJOR}.{minor}")
    } else {
        format!("{MAJOR}.{minor}.{PATCH}")
    };
    let version: Cow<_> = match &git_hash {
        Some(git_hash) => format!("{} ({})", calver, &git_hash[..8]).into(),
        None => calver.into(),
    };

    println!(
        "cargo:rustc-env=BUILD_TARGET={}",
        std::env::var("TARGET").unwrap()
    );

    println!("cargo:rustc-env=VERSION_AND_GIT_HASH={}", version);

    // helide's own version: HELIDE_VERSION when set, else the nearest vX.Y.Z tag. A build a few
    // commits past its tag reads like 0.2.16+3. The git hash follows, as in Helix's.
    println!("cargo:rerun-if-env-changed=HELIDE_VERSION");
    let helide = std::env::var("HELIDE_VERSION")
        .ok()
        .filter(|v| !v.is_empty())
        .or_else(|| {
            Command::new("git")
                .args(["describe", "--tags", "--match", "v[0-9]*"])
                .output()
                .ok()
                .filter(|output| output.status.success())
                .and_then(|x| String::from_utf8(x.stdout).ok())
                .map(|tag| helide_version(tag.trim()))
        })
        .unwrap_or_else(|| "dev".to_string());
    let helide = match &git_hash {
        Some(git_hash) => format!("{} ({})", helide.trim_start_matches('v'), &git_hash[..8]),
        None => helide.trim_start_matches('v').to_string(),
    };
    println!("cargo:rustc-env=HELIDE_VERSION_AND_GIT_HASH={}", helide);

    if git_hash.is_none() {
        return;
    }

    // we need to revparse because the git dir could be anywhere if you are
    // using detached worktrees but there is no good way to obtain an OsString
    // from command output so for now we can't accept non-utf8 paths here
    // probably rare enough where it doesn't matter tough we could use gitoxide
    // here but that would be make it a hard dependency and slow compile times
    let Some(git_dir): Option<String> = Command::new("git")
        .args(["rev-parse", "--git-dir"])
        .output()
        .ok()
        .filter(|output| output.status.success())
        .and_then(|x| String::from_utf8(x.stdout).ok())
        .map(|x| x.trim().to_string())
    else {
        return;
    };
    // If heads starts pointing at something else (different branch)
    // we need to return
    // A new tag on the same commit changes helide's version without moving HEAD.
    for tags in ["refs/tags", "packed-refs"] {
        let path = Path::new(&git_dir).join(tags);
        if path.exists() {
            println!("cargo:rerun-if-changed={}", path.display());
        }
    }
    let head = Path::new(&git_dir).join("HEAD");
    if head.exists() {
        println!("cargo:rerun-if-changed={}", head.display());
    }
    // if the thing head points to (branch) itself changes
    // we need to return
    let Some(head_ref): Option<String> = Command::new("git")
        .args(["symbolic-ref", "HEAD"])
        .output()
        .ok()
        .filter(|output| output.status.success())
        .and_then(|x| String::from_utf8(x.stdout).ok())
        .map(|x| x.trim().to_string())
    else {
        return;
    };
    let head_ref = Path::new(&git_dir).join(head_ref);
    if head_ref.exists() {
        println!("cargo:rerun-if-changed={}", head_ref.display());
    }
}

/// `v0.2.16` stays `v0.2.16`; `v0.2.16-3-gabcdef12` (three commits past the tag) becomes `v0.2.16+3`.
fn helide_version(described: &str) -> String {
    let mut parts = described.rsplitn(3, '-');
    match (parts.next(), parts.next(), parts.next()) {
        (Some(hash), Some(ahead), Some(tag))
            if hash.starts_with('g') && ahead.parse::<u32>().is_ok() =>
        {
            format!("{tag}+{ahead}")
        }
        _ => described.to_string(),
    }
}
