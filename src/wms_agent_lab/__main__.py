"""运行 python -m wms_agent_lab 时，从这里进入命令行程序。"""

from .cli import main

# 运行 python -m wms_agent_lab 时会进入此文件，类似 Java 8 的 main 入口。
# 把 CLI 返回的退出码交给操作系统，便于脚本判断命令是否成功。
raise SystemExit(main())
