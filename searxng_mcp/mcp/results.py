"""The search results returned by SearXNG."""

import dataclasses
import re


@dataclasses.dataclass(frozen=True)
class WebResult:
    """One web page found by a search.

    Attributes:
        title: The page title.
        url: The page address.
        snippet: A short extract from the page.
    """

    title: str
    url: str
    snippet: str

    @classmethod
    def from_json(cls, item: dict) -> "WebResult":
        """Creates a result from one entry of the SearXNG response."""
        return cls(
            title=(item.get("title") or "").strip(),
            url=(item.get("url") or "").strip(),
            snippet=(item.get("content") or "").strip(),
        )

    @property
    def page_key(self) -> str:
        """Key used to spot the same page returned by several engines."""
        url = self.url.lower().split("#", 1)[0].rstrip("/")
        return re.sub(r"^https?://(www\.)?", "", url)

    def to_text(self) -> str:
        """Returns the title, URL and snippet on separate lines."""
        parts = [self.title, self.url, self.snippet]
        return "\n".join(part for part in parts if part)


@dataclasses.dataclass(frozen=True)
class ImageResult:
    """One image found by a search.

    Attributes:
        title: The image title, safe to use in a markdown link.
        source: The address of the picture itself, not the page it is on.
    """

    title: str
    source: str

    @classmethod
    def from_json(cls, item: dict) -> "ImageResult":
        """Creates a result from one entry of the SearXNG response."""
        title = (item.get("title") or "image").strip()
        return cls(
            title=title.replace("[", "").replace("]", "").replace("\n", " "),
            source=(item.get("img_src") or "").strip(),
        )

    @property
    def has_valid_source(self) -> bool:
        """Whether the image address can be opened by a client."""
        return self.source.startswith("http")

    def to_markdown(self) -> str:
        """Returns the image as an embeddable markdown link."""
        return f"![{self.title}]({self.source})"
