from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re

from rank_bm25 import BM25Okapi


@dataclass(frozen=True)
class PolicySection:
    section_id: str
    title: str
    content: str


class PolicyRepository:
    SUBSECTION_PATTERN = re.compile(
        r"^\*\*(?P<section_id>\d+\.\d+)\s+(?P<title>.+?)\.\*\*",
        re.MULTILINE,
    )

    TOP_LEVEL_PATTERN = re.compile(
        r"^##\s+(?P<section_id>\d+)\.\s+(?P<title>.+?)\s*$",
        re.MULTILINE,
    )

    TOKEN_PATTERN = re.compile(r"[a-z0-9]+")

    def __init__(self) -> None:
        self.policy_file = (
            Path(__file__).resolve().parents[3]
            / "data"
            / "trendly_policy.md"
        )


    def _tokenize(self, text: str) -> list[str]:
        tokens = self.TOKEN_PATTERN.findall(text.lower())
        normalized_tokens = []

        for token in tokens:
            if len(token) > 4 and token.endswith("ies"):
                token = f"{token[:-3]}y"
            elif len(token) > 4 and token.endswith("ing"):
                token = token[:-3]
            elif len(token) > 3 and token.endswith("ed"):
                token = token[:-2]
            elif len(token) > 3 and token.endswith("s"):
                token = token[:-1]

            normalized_tokens.append(token)

        return normalized_tokens
        

    @lru_cache(maxsize=1)
    def get_sections(self) -> list[PolicySection]:
        policy_text = self.policy_file.read_text(encoding="utf-8")

        subsection_matches = list(
            self.SUBSECTION_PATTERN.finditer(policy_text)
        )
        top_level_matches = list(
            self.TOP_LEVEL_PATTERN.finditer(policy_text)
        )

        boundaries = sorted(
            {
                match.start()
                for match in subsection_matches + top_level_matches
            }
        )


        def next_boundary(position: int) -> int:
            return next(
                (boundary for boundary in boundaries if boundary > position),
                len(policy_text),
            )

        sections: list[tuple[int, PolicySection]] = []

        for match in subsection_matches:
            content_end = next_boundary(match.start())
            content = policy_text[match.start():content_end].strip()

            sections.append(
                (
                    match.start(),
                    PolicySection(
                        section_id=match.group("section_id"),
                        title=match.group("title"),
                        content=content,
                    ),
                )
            )

        for index, match in enumerate(top_level_matches):
            next_top_level_start = (
                top_level_matches[index + 1].start()
                if index + 1 < len(top_level_matches)
                else len(policy_text)
            )

            contains_subsections = any(
                match.start() < subsection.start() < next_top_level_start
                for subsection in subsection_matches
            )

            if contains_subsections:
                continue

            content = policy_text[
                match.start():next_top_level_start
            ].strip()

            # Do not include the policy footer in the safety section.
            content = re.split(r"\n---\s*\n", content, maxsplit=1)[0].strip()

            sections.append(
                (
                    match.start(),
                    PolicySection(
                        section_id=match.group("section_id"),
                        title=match.group("title"),
                        content=content,
                    ),
                )
            )

        return [
            section
            for _, section in sorted(sections, key=lambda item: item[0])
        ]


    @lru_cache(maxsize=1)
    def _get_bm25_index(self) -> tuple[BM25Okapi, tuple[PolicySection, ...]]:
        sections = tuple(self.get_sections())

        corpus = [
            self._tokenize(f"{section.title} {section.title} {section.content}")
            for section in sections
        ]

        return BM25Okapi(corpus), sections

    def search(
        self,
        query: str,
        limit: int = 3,
    ) -> list[PolicySection]:
        query_tokens = self._tokenize(query)

        if not query_tokens:
            return []

        bm25, sections = self._get_bm25_index()
        scores = bm25.get_scores(query_tokens)

        ranked_results = sorted(
            zip(scores, sections),
            key=lambda item: item[0],
            reverse=True,
        )

        return [
            section
            for score, section in ranked_results[:limit]
            if score > 0
        ]