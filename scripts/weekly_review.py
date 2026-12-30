"""Phase 8 weekly forward-test review (markdown), for the week ending on --end (default today).

uv run python scripts/weekly_review.py [--end YYYY-MM-DD] [--out reports/weekly]
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import date
from pathlib import Path

from algo.core.clock import SystemClock, today_ist
from algo.core.settings import load_settings
from algo.review.weekly import build_review, markdown
from algo.storage.db import make_engine


async def main(args: argparse.Namespace) -> int:
    settings = load_settings()
    url = settings.secrets.database_url
    if url is None:  # pragma: no cover
        return 2
    engine = make_engine(url.get_secret_value())
    end = date.fromisoformat(args.end) if args.end else today_ist(SystemClock())
    try:
        text = markdown(await build_review(engine, settings.config, end))
    finally:
        await engine.dispose()
    print(text)
    if args.out:
        out = Path(args.out) / f"review_{end.isoformat()}.md"
        await asyncio.to_thread(out.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(out.write_text, text, "utf-8")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--end")
    parser.add_argument("--out")
    sys.exit(asyncio.run(main(parser.parse_args())))
