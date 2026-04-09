import dataclasses
import functools
import re
from typing import Literal

from django.contrib.postgres.search import CombinedSearchVector, SearchHeadline, SearchQuery, SearchQueryCombinable, SearchRank, SearchVector
from django.db.models.expressions import Combinable

type _Expression = str | Combinable | SearchQueryCombinable

# if we need some search customization, we should consider adding hunspell dictionary
# with custom patches, i.e. to add synonyms or prevent
# https://www.postgresql.org/docs/current/textsearch-dictionaries.html#TEXTSEARCH-ISPELL-DICTIONARY
LANGUAGE = "english"
type Weight = Literal['A', 'B', 'C', 'D']

def create_vector(*exprs: tuple[_Expression, Weight]) -> SearchVector | CombinedSearchVector:
    assert len(exprs) != 0
    vectors = [
        SearchVector(expr, config=LANGUAGE, weight=weight)
        for expr, weight in exprs
    ]
    return functools.reduce(lambda x, y: x + y, vectors)

HEADLINE_START = '\x1bSTART\x1b'
HEADLINE_STOP = '\x1bSTOP\x1b'
HEADLINE_SEPARATOR = '\x1bSEP\x1b'

def create_autocomplete_query(query: str) -> SearchQuery:
    """
    For autocomplete, we treat the last word as incomplete, so we try to do prefix search.
    Rest of the string is parsed as websearch
    """
    *rest, last_word = query.rsplit(' ', maxsplit=1)
    rest = next(iter(rest), "")
    if last_word and last_word.isalnum():
        prefix = SearchQuery(f"{last_word}:*", config="simple", search_type="raw") \
               | SearchQuery(last_word, config=LANGUAGE)

        if rest:
            return SearchQuery(rest, config=LANGUAGE, search_type="websearch") & prefix
        else:
            return prefix
    else:
        return SearchQuery(rest, config=LANGUAGE, search_type="websearch")

def headline(expression, query) -> SearchHeadline:
    return SearchHeadline(
        expression, query,
        config=LANGUAGE,
        start_sel=HEADLINE_START,
        stop_sel=HEADLINE_STOP,
        max_words=20,
        min_words=5, # shows first 5 words if there is no match
        max_fragments=5,
        fragment_delimiter=HEADLINE_SEPARATOR
    )

@dataclasses.dataclass(frozen=True)
class HeadlineFragment:
    """
    Fragment of the highlighted document
    len(highlighed) == len(other) - 1
    """
    highlighted: list[str]
    other: list[str]

    def is_degenerate(self): return len(self.highlighted) == 0

    def __str__(self):
        return self.other[0] + \
            "".join("[[" + hl + "]]" + other
                    for hl, other in zip(self.highlighted, self.other[1:], strict=True))

    def original_text(self):
        return self.other[0] + \
            "".join(hl + other
                    for hl, other in zip(self.highlighted, self.other[1:], strict=True))

    def asdict(self):
        return dataclasses.asdict(self)


def parse_headline(headline: str) -> list[HeadlineFragment]:
    result = []
    for fragment in headline.split(HEADLINE_SEPARATOR):
        # tokens will contain something like prefix, highlight1, mid, highligh2, suffix
        # even elements are highlighted, odd ones are something in between
        tokens = re.split(re.escape(HEADLINE_START) + "(.*?)" + re.escape(HEADLINE_STOP), fragment)
        assert len(tokens) % 2 == 1
        result.append(HeadlineFragment(
            highlighted=tokens[1::2],
            other=tokens[0::2]
        ))
    return result


def merge_headlines(*headlines: list[HeadlineFragment] | str) -> list[HeadlineFragment]:
    """
    Drops headlines without any matches.
    Unless no matches are found, in which case we return the first HeadlineFragment
        (i.e. probably the start of the main document)
    """
    parsed = [
            parse_headline(hl) if isinstance(hl, str) else hl
            for hl in headlines
    ]
    result = []
    for hl in parsed:
        if all(fr.is_degenerate() for fr in hl):
            pass
        else:
            result.extend(hl)

    if len(result) == 0:
        return parsed[0]
    return result


def rank(expr, query: SearchQuery) -> SearchRank:
    # normalization: https://www.postgresql.org/docs/current/textsearch-controls.html#TEXTSEARCH-RANKING
    # we choose 1: divides the rank by 1 + the logarithm of the document length
    #         + 4: divides the rank by the mean harmonic distance between extents
    return SearchRank(expr, query, normalization=5, cover_density=True)


# def search[T: Model](qs: QuerySet[T], tsvector: _Expression, query: str | SearchQuery, *,
#                      headline: Mapping[str, _Expression] = MappingProxyType({}),
# ) -> QuerySet[T]:
#     # parse as websearch to allow google like syntax (i.e. -avoid, "words should be together", …)
#     query = query \
#             if isinstance(query, SearchQuery) \
#             else SearchQuery(query, search_type="websearch", config=LANGUAGE)
#
#     # normalization: https://www.postgresql.org/docs/current/textsearch-controls.html#TEXTSEARCH-RANKING
#     # we choose 1: divides the rank by 1 + the logarithm of the document length
#     #         + 4: divides the rank by the mean harmonic distance between extents
#
#     headline_query = {
#         f"ftsearch_hl_{key}": headline('ftsearch_vector', )
#         for key, expr in headline.items()
#     }
#
#     return qs.annotate(
#         ftsearch_vector = tsvector,
#         ftsearch_rank = SearchRank('ftsearch_vector', query, normalization=5, cover_density=True),
#     )
