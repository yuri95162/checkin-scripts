"""旧路径兼容入口，公共实现由 QinglongScripts 维护。"""
import importlib.util
from pathlib import Path

_source = Path(__file__).resolve().parents[1] / "QinglongScripts" / Path(__file__).name
_spec = importlib.util.spec_from_file_location("shared_" + _source.stem, _source)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("_")})
