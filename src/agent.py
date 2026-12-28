"""兼容旧入口；实际逻辑位于 cribagent.cli。"""

from cribagent.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
