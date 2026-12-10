//! Joins soft-wrapped Markdown prose without flattening Markdown structure: the `:unwrapmd`
//! command. A port of the unwrap-md script with two fixes: a line ending in two spaces keeps
//! them, so the hard break survives, and a `* * *` or `- - -` rule is not taken for a list item.

/// Unwraps `source`, joining output lines with `line_ending`. Blank lines outside code fences
/// collapse to one and leading blank lines go; the result has no final line ending.
pub fn unwrap(source: &str, line_ending: &str) -> String {
    let lines: Vec<&str> = source.lines().collect();
    let mut output: Vec<String> = Vec::new();
    let mut paragraph: Vec<&str> = Vec::new();
    let mut fence_marker: Option<(char, usize)> = None;

    fn flush(paragraph: &mut Vec<&str>, output: &mut Vec<String>) {
        if paragraph.is_empty() {
            return;
        }
        let mut joined = paragraph
            .iter()
            .map(|part| part.trim())
            .collect::<Vec<_>>()
            .join(" ");
        if paragraph.last().is_some_and(|last| last.ends_with("  ")) {
            joined.push_str("  ");
        }
        output.push(joined);
        paragraph.clear();
    }

    for (index, &line) in lines.iter().enumerate() {
        if let Some(marker) = fence(line) {
            flush(&mut paragraph, &mut output);
            match fence_marker {
                None => fence_marker = Some(marker),
                Some(open) if marker.0 == open.0 && marker.1 >= open.1 => fence_marker = None,
                Some(_) => {}
            }
            output.push(line.to_string());
            continue;
        }

        if fence_marker.is_some() {
            output.push(line.to_string());
            continue;
        }

        if line.trim().is_empty() {
            flush(&mut paragraph, &mut output);
            if output.last().is_some_and(|last| !last.is_empty()) {
                output.push(String::new());
            }
            continue;
        }

        // A `* * *` rule is not a list item, though it starts like one.
        if list_item(line) && !thematic_break(indent3(line)) {
            flush(&mut paragraph, &mut output);
            paragraph.push(line);
            continue;
        }

        let next = lines.get(index + 1).copied().unwrap_or("");
        if structural(line) || table_divider(line) || setext(line) || setext(next) {
            flush(&mut paragraph, &mut output);
            output.push(line.to_string());
            continue;
        }

        // Two trailing spaces and <br> are intentional Markdown line breaks.
        if line.ends_with("  ") || line.trim_end().to_lowercase().ends_with("<br>") {
            paragraph.push(line);
            flush(&mut paragraph, &mut output);
            continue;
        }

        paragraph.push(line);
    }

    flush(&mut paragraph, &mut output);
    while output.last().is_some_and(|last| last.trim().is_empty()) {
        output.pop();
    }
    output.join(line_ending)
}

/// Strips up to three leading spaces, as CommonMark allows before block markers.
fn indent3(line: &str) -> &str {
    let spaces = line.len() - line.trim_start_matches(' ').len();
    &line[spaces.min(3)..]
}

/// A code fence opener or closer: its character and length.
fn fence(line: &str) -> Option<(char, usize)> {
    let rest = line.trim_start();
    let c = rest.chars().next().filter(|c| matches!(c, '`' | '~'))?;
    let len = rest.chars().take_while(|&x| x == c).count();
    (len >= 3).then_some((c, len))
}

fn list_item(line: &str) -> bool {
    let rest = indent3(line);
    let after = if let Some(rest) = rest.strip_prefix(['-', '+', '*']) {
        rest
    } else {
        let digits = rest.len() - rest.trim_start_matches(|c: char| c.is_ascii_digit()).len();
        if digits == 0 {
            return false;
        }
        match rest[digits..].strip_prefix(['.', ')']) {
            Some(rest) => rest,
            None => return false,
        }
    };
    after.starts_with(char::is_whitespace)
}

fn structural(line: &str) -> bool {
    let rest = indent3(line);
    atx_heading(rest)
        || thematic_break(rest)
        || rest.starts_with('>')
        || link_definition(rest)
        || rest.starts_with('<')
        || line.trim_start().starts_with('|')
        || indented_code(line)
}

fn atx_heading(rest: &str) -> bool {
    let hashes = rest.len() - rest.trim_start_matches('#').len();
    (1..=6).contains(&hashes) && rest[hashes..].starts_with(char::is_whitespace)
}

fn thematic_break(rest: &str) -> bool {
    let Some(c) = rest.chars().next().filter(|c| matches!(c, '-' | '*' | '_')) else {
        return false;
    };
    rest.chars().all(|x| x == c || x.is_whitespace())
        && rest.chars().filter(|&x| x == c).count() >= 3
}

fn link_definition(rest: &str) -> bool {
    let Some(inner) = rest.strip_prefix('[') else {
        return false;
    };
    let Some(close) = inner.find(']') else {
        return false;
    };
    close > 0
        && inner[close + 1..]
            .strip_prefix(':')
            .is_some_and(|after| after.starts_with(char::is_whitespace))
}

fn indented_code(line: &str) -> bool {
    let spaces = line.len() - line.trim_start_matches(' ').len();
    spaces >= 4 && line[spaces..].starts_with(|c: char| !c.is_whitespace())
}

/// A table's header divider, such as `| --- | :-: |`: at least two cells of three or more dashes.
fn table_divider(line: &str) -> bool {
    let mut rest = line.trim();
    rest = rest.strip_prefix('|').unwrap_or(rest);
    rest = rest.strip_suffix('|').unwrap_or(rest);
    let cells: Vec<&str> = rest.split('|').collect();
    cells.len() >= 2
        && cells.iter().all(|cell| {
            let cell = cell.trim();
            let cell = cell.strip_prefix(':').unwrap_or(cell);
            let cell = cell.strip_suffix(':').unwrap_or(cell);
            cell.len() >= 3 && cell.chars().all(|c| c == '-')
        })
}

fn setext(line: &str) -> bool {
    let rest = line.trim();
    !rest.is_empty() && (rest.chars().all(|c| c == '=') || rest.chars().all(|c| c == '-'))
}

#[cfg(test)]
mod tests {
    use super::unwrap;

    fn check(input: &str, expected: &str) {
        assert_eq!(unwrap(input, "\n"), expected);
    }

    #[test]
    fn joins_paragraphs() {
        check(
            "one\ntwo\n  three\n\n\n\nfour\nfive\n",
            "one two three\n\nfour five",
        );
    }

    #[test]
    fn keeps_structure() {
        check(
            "# Title\nprose\nmore\n> quote\n> more\n---\n| a | b |\n|---|---|\n    code\n[x]: http://x\n<div>\n",
            "# Title\nprose more\n> quote\n> more\n---\n| a | b |\n|---|---|\n    code\n[x]: http://x\n<div>",
        );
    }

    #[test]
    fn keeps_fences() {
        check(
            "a\nb\n````\nx\n```\ny\n````\nc\nd",
            "a b\n````\nx\n```\ny\n````\nc d",
        );
    }

    #[test]
    fn list_items_take_continuations() {
        check(
            "- one\n  wrapped\n- two\n1. three\n   wrapped\n2) four",
            "- one wrapped\n- two\n1. three wrapped\n2) four",
        );
    }

    #[test]
    fn setext_and_breaks() {
        check(
            "Title\n=====\nhard  \nbreak\nsoft<br>\nnext",
            "Title\n=====\nhard  \nbreak soft<br>\nnext",
        );
    }

    #[test]
    fn thematic_breaks_need_three() {
        check("a\n* * *\nb\n**\nc", "a\n* * *\nb ** c");
    }

    #[test]
    fn line_ending() {
        assert_eq!(unwrap("a\r\nb\r\n\r\nc\r\n", "\r\n"), "a b\r\n\r\nc");
    }
}
