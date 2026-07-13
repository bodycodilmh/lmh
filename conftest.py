"""pytest가 scripts/ 아래 saramin 패키지를 import할 수 있도록 경로 추가."""

import os
import sys

_SCRIPTS = os.path.join(os.path.dirname(__file__), "scripts")
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
