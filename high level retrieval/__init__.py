"""High-level HIRA retrieval: vector search, graph expand, cross-encoder pack.

No CLI flags. Configure via variables in main.py or by calling:

    from tools import search_hira_high
    from main import HighLevelRetrievalRunner
"""

from tools import SEARCH_HIRA_HIGH_DESCRIPTION, search_hira_high, search_hira_high_dict

__all__ = [
    "search_hira_high",
    "search_hira_high_dict",
    "SEARCH_HIRA_HIGH_DESCRIPTION",
]
