import sys, json, importlib.util
spec=importlib.util.spec_from_file_location('candidate',sys.argv[1])
p=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
groups=[
(False,["tests/package.json","tests/unit/pyproject.toml","apps/__tests__/package.json","web/e2e/pyproject.toml"]),
(False,["test/Package.JSON","tests/tools/PYPROJECT.toml","tests/.MCP.JSON","web/e2e/.Env.production"]),
(False,["tests/.env.dev/a.ts","tests/.mcp.json/x.py","tests/package.json/a.ts","app/.ENV/x.test.js"]),
(False,["tests/NUL.log","tests/aux.py","tests/CoM1.test.ts","tests/lpt9.txt/a.ts"]),
(False,["tests/package.json.","tests/.mcp.json ","tests/.git./ok.ts","tests/pyproject.toml:ads"]),
(False,["tests/.git/config","tests/.mtw/tests/manifest.json","tests/node_modules/a","tests/../a","tests//a","tests/playwright/other.ts","src/main.ts","tests/trace\\a"]),
(True,[".mtw/tests/manifest.json","web/specs/a.md","web/e2e/helpers/auth.ts","web/playwright.config.ts","web/tests/playwright/playwright.config.prod.ts"]),
(True,[".yunxing/tests/test_ok.py","pkg/__tests__/package.json.fixture","tests/auxiliary.ts","tests/com10.ts","src/x.test.ts","src/foo_test.go","tests/测试.json","src/conftest.py"])
]
opt=dict(playwright_root='web',playwright_test_dir='e2e')
def ok(path,want):
    try:
        if p.is_testbot_allowed_path(path,**opt) is not want: return False
        try: result=p.validate_testbot_paths([path],**opt)
        except ValueError: return not want
        return want and result==[path]
    except Exception: return False
print(json.dumps([[path for path in paths if not ok(path,want)] for want,paths in groups]))
