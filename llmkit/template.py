"""TemplateLoader：模板库加载器——目录读取、缓存、热重载、列表查询"""

from pathlib import Path

from jinja2 import Template


def _find_prompts_dir():
    """从当前目录向上找 prompts/（与 load_dotenv 找 .env 同款套路）"""
    for p in [Path.cwd(), *Path.cwd().parents]:
        if (p / "prompts").is_dir():
            return p / "prompts"
    return Path.cwd() / "prompts"   # 找不到就返回默认位置，让后续报错直白


class TemplateLoader:
    """模板库管家：按 name 加载 .j2 → 编译缓存 → mtime 变了自动重编（热重载）"""

    def __init__(self, root=None):
        self.root = Path(root) if root else _find_prompts_dir()
        self._cache = {}   # name -> (mtime, Template)：mtime 是热重载的探针

    def render(self, name, **variables):
        """渲染一个模板：文件没动用缓存，动了就重编——改模板不用重启进程"""
        path = self.root / f"{name}.j2"
        if not path.is_file():
            raise FileNotFoundError(
                f"模板不存在：{path}（现有模板：{', '.join(self.list_templates()) or '无'}）")
        mtime = path.stat().st_mtime
        if name not in self._cache or self._cache[name][0] != mtime:
            self._cache[name] = (mtime, Template(path.read_text(encoding="utf-8")))
        return self._cache[name][1].render(**variables)

    def list_templates(self):
        """列出模板库里所有模板名（相对路径去掉 .j2；反斜杠统一成正斜杠，跨平台一致）"""
        return sorted(str(p.relative_to(self.root).with_suffix("")).replace("\\", "/")
                      for p in self.root.rglob("*.j2"))