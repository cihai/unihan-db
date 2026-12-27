"""Tests for bootstrapping of UNIHAN."""

from __future__ import annotations

import typing as t

from unihan_db import bootstrap
from unihan_db.tables import Base, Unhn

if t.TYPE_CHECKING:
    import pathlib

    import sqlalchemy
    from sqlalchemy.orm import Session

    from .types import UnihanOptions


def test_reflect_db(
    tmpdb_file: pathlib.Path,
    unihan_options: UnihanOptions,
    metadata: sqlalchemy.MetaData,
) -> None:
    """Test is_bootstrapped()."""
    assert not bootstrap.is_bootstrapped(metadata)


def test_import_object(session: Session, engine: sqlalchemy.Engine) -> None:
    """Test importing and querying of character to Unhn table."""
    Base.metadata.create_all(engine)
    session.add(Unhn(char="好", ucn="U+4E09"))
    session.commit()

    assert session.query(Unhn)
    assert session.query(Unhn).count() == 1


def test_import_unihan(
    zip_file: pathlib.Path,
    session: Session,
    engine: sqlalchemy.Engine,
    unihan_options: UnihanOptions,
) -> None:
    """Test creation of UNIHAN database."""
    Base.metadata.create_all(bind=engine)


def test_import_unihan_raw(
    zip_file: pathlib.Path,
    session: Session,
    engine: sqlalchemy.Engine,
    unihan_options: UnihanOptions,
) -> None:
    """Test import of UNIHAN data to database."""
    Base.metadata.create_all(bind=engine)

    bootstrap.bootstrap_unihan(session, unihan_options)

    session.commit()


def test_import_kKangXi(unihan_options: UnihanOptions) -> None:
    """Each Kangxi position keeps its page, character and virtual flag."""
    session = bootstrap.get_session("sqlite://")
    bootstrap.bootstrap_unihan(session, unihan_options)

    def positions(char: str) -> list[tuple[int, int, int]]:
        unhn = session.query(Unhn).filter_by(char=char).one()
        return [
            (location.page, location.character, location.virtual)
            for kangxi in unhn.kKangXi
            for location in kangxi.locations
        ]

    assert positions("㐀") == [(78, 1, 0)]
    assert positions("㐂") == [(78, 10, 1)]
    assert positions("关") == [(127, 7, 0), (879, 5, 0)]


def test_import_japanese_variants(unihan_options: UnihanOptions) -> None:
    """Old and new Japanese forms link to each other's codepoints."""
    session = bootstrap.get_session("sqlite://")
    bootstrap.bootstrap_unihan(session, unihan_options)

    def lookup(char: str) -> Unhn:
        return session.query(Unhn).filter_by(char=char).one()

    assert [v.ucn for v in lookup("乘").kJapaneseNewVariant] == ["U+4E57"]
    assert [v.ucn for v in lookup("乗").kJapaneseOldVariant] == ["U+4E58"]
    assert [v.ucn for v in lookup("弁").kJapaneseOldVariant] == [
        "U+74E3",
        "U+8FA8",
        "U+8FAF",
    ]
