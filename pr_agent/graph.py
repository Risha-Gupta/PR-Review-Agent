# pr_agent/graph.py
import sqlite3
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from .state import ReviewState
from . import nodes as n
from . import store
from .config import DB_PATH

def build_graph(db_path: str = None):
    path = db_path or DB_PATH
    saver_conn = sqlite3.connect(path, check_same_thread=False)
    saver = SqliteSaver(saver_conn)
    app_conn = store.conn() if db_path is None else _store_conn(path)
    g = StateGraph(ReviewState)
    for name, fn in [("fetch_pr", n.fetch_pr), ("analyze_diff", n.analyze_diff),
                     ("run_checks", n.run_checks), ("draft_review", n.draft_review),
                     ("validate", n.validate), ("human_approval", n.human_approval),
                     ("post_comment", n.make_post_comment(app_conn))]:
        g.add_node(name, fn)
    g.add_edge(START, "fetch_pr")
    g.add_conditional_edges("fetch_pr", n.route_error("analyze_diff"), ["analyze_diff", END])
    g.add_conditional_edges("analyze_diff", n.route_error("run_checks"), ["run_checks", END])
    g.add_edge("run_checks", "draft_review")
    g.add_conditional_edges("draft_review", n.route_error("validate"), ["validate", END])
    g.add_conditional_edges("validate", n.route_validate, ["draft_review", "human_approval", END])
    g.add_conditional_edges("human_approval", n.route_decision, ["post_comment", END])
    g.add_edge("post_comment", END)
    return g.compile(checkpointer=saver)

def _store_conn(path):
    import pr_agent.config as cfg
    cfg.DB_PATH = path
    return store.conn()