# Stone Age Mini Mobs

Open [the review sheet](MergedLands-Exports/Stone-Age-Review.png) or the packed [Blender scene](MergedLands-Exports/Stone%20Age.blend). Frame 1 shows the front view and frame 2 shows the three-quarter view. The poses are for inspection only.

The scene includes a hidden R6 source collection. Each character uses a separate copy of its six-part Blender rig. One Blender unit represents one stud. The head uses the classic rounded display shape on a 2 × 1 × 1 head part. The Brute’s root carries the uniform 1.2 scale. These are Blender assemblies for visual review. There are no Roblox scripts or live game changes.

The four character folders contain only the accessory GLBs. Each is a single rigid mesh with an embedded 128 × 128 swatch texture. The helmet includes a second material for its glowing eyes. Align each origin and orientation with the named body part in the neutral pose. Apply the character scale once at the root. The accessories use the unscaled rig’s local coordinates. See [mounts.json](MergedLands-Exports/mounts.json) for the exact bindings and triangle counts. The flat 1024 × 512 body prints are packed into the Blender scene.

## Rebuild on Windows

The build uses Blender 5.2, Python 3.12, Pillow, and Blender MCP. Run these commands in the repository root. The build regenerates the local exports.

```powershell
uv venv .blender-tools --python 3.12
uv pip install --python .blender-tools\Scripts\python.exe mcp-for-blender==2.7.0 pillow==13.0.0
.\.blender-tools\Scripts\python.exe paint.py
.\.blender-tools\Scripts\python.exe mcp_build.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background 'MergedLands-Exports\Stone Age.blend' --python-exit-code 1 --python render.py
.\.blender-tools\Scripts\python.exe sheet.py
.\.blender-tools\Scripts\python.exe verify.py
```

The MCP runner sends the build to the bundled Blender add-on in a separate background process. No running editor session is required. The preview sheet uses the Segoe UI fonts bundled with Windows.
