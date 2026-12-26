"""One-shot Blender MCP build using its bundled add-on inside a fresh headless Blender.
Use a local subprocess transport so no socket, live user scene or preferences are needed.
"""
import os, sys, subprocess, asyncio
from pathlib import Path
root = Path(__file__).resolve().parent
os.chdir(root)
os.environ["DISABLE_TELEMETRY"] = "1"
work = root / ".render"
work.mkdir(exist_ok=True)
blender = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
if "--background" in sys.argv:
    sys.path.insert(0, str(root / ".blender-tools/Lib/site-packages/blender_mcp/bundled"))
    import addon
    print(addon.BlenderMCPServer().execute_code((work / "job.py").read_text("utf8"))["result"])
else:
    import blender_mcp.server as server

    class LocalBatch:
        def send_command(self, op, params):
            assert op == "execute_code"
            (work / "job.py").write_text(params["code"], "utf8")
            call = subprocess.run([blender, "--background", "--factory-startup", "--python-exit-code",
                                   "1", "--python", __file__], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            out = call.stdout.decode(errors="replace")
            (work/"build.log").write_text(out, "utf8")
            if call.returncode:
                raise RuntimeError(out[-2600:])
            return {"result":out[-1100:]}

    async def build():
        server.get_blender_connection = LocalBatch
        code = (root / "stone_age.py").read_text("utf8")
        result = await server.mcp.call_tool("execute_blender_code", {"code":code})
        print(result)
        if "Code executed successfully" not in str(result):
            sys.exit(1)

    asyncio.run(build())
