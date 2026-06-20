"""Test that the incremental query only picks messages without a score yet."""

import duckdb

from enrichment.classify import SELECT_TODO


def test_select_todo_skips_already_scored():
    con = duckdb.connect(":memory:")
    con.execute("create schema staging")
    con.execute("create schema scores")
    con.execute("create table staging.stg_communications (communication_id varchar, body varchar)")
    con.execute("create table scores.communication_scores (communication_id varchar)")
    con.execute("insert into staging.stg_communications values ('a', 'x'), ('b', 'y'), ('c', 'z')")
    con.execute("insert into scores.communication_scores values ('b')")

    todo = con.execute(SELECT_TODO, [10]).fetchall()
    ids = sorted(row[0] for row in todo)

    assert ids == ["a", "c"]


def test_select_todo_respects_limit():
    con = duckdb.connect(":memory:")
    con.execute("create schema staging")
    con.execute("create schema scores")
    con.execute("create table staging.stg_communications (communication_id varchar, body varchar)")
    con.execute("create table scores.communication_scores (communication_id varchar)")
    con.execute("insert into staging.stg_communications values ('a', 'x'), ('b', 'y'), ('c', 'z')")

    todo = con.execute(SELECT_TODO, [2]).fetchall()

    assert len(todo) == 2
