# Test Nirvana in Roblox Studio

This workflow exports plain Luau. No plugin or network service is needed. The user confirmed this M1 demo executed correctly in Studio. Automated compiler checks alone do not establish engine execution. For M2, follow [the interactive game guide](M2_ROBLOX_STUDIO.md).

1. In PowerShell, open `E:\Nirvana`. Run setup if necessary, then compile and copy:

   ```powershell
   .\nirvana.cmd check examples\demo.nir
   .\nirvana.cmd build examples\demo.nir --target luau
   Get-Content -Raw -Encoding UTF8 examples\demo.luau | Set-Clipboard
   ```

   The pre-generated `examples\demo.luau` can also be opened and copied directly without setup.

2. Open Roblox Studio and create a new **Baseplate** place.
3. Open **Explorer**, **Properties**, and **Output** if they are hidden. In Explorer, select **ServerScriptService**, insert a new **Script**, and name it `NirvanaDemo`. Use a new script dedicated to this demo; keep other scripts intact.
4. Open `NirvanaDemo`, replace only its starter contents with the copied Luau, and ensure the Script is enabled. Use an ordinary server **Script**.
5. Press **Play** (F5). In Explorer, expand **Workspace**. Find the following newly created parts. Select `house` and press **F** in the 3D viewport to focus the camera if needed.

| Displayed name | Color RGB | Size X Y Z | Position X Y Z |
| --- | --- | --- | --- |
| house | green: 0 255 0 | 8 8 8 | -16 4 -20 |
| tower | blue: 0 0 255 | 6 14 6 | 0 7 -20 |
| stage | orange: 255 165 0 | 10 4 8 | 16 2 -20 |
| Part | red: 255 0 0 | 4 4 4 | -5 2 -6 |
| Part | purple: 128 0 128 | 4 4 4 | 5 2 -6 |

All five should have **Anchored = true** and **Parent = Workspace**. The two unnamed objects intentionally both display `Part`. No existing Baseplate or SpawnLocation is recolored or renamed. Output should contain no errors from `NirvanaDemo`.

6. Press **Stop**. Edit `examples\demo.nir`, compile again, replace the contents of the same `NirvanaDemo` Script, and press Play again. Runtime-created parts are observed during Play; the saved source remains the Script.
7. For Romanian, compile `examples\demo-ro.nir --language ro`. It generates the same five-part scene. `examples\casa.nir --language ro` separately demonstrates the preserved Romanian name `casă`.

If no parts appear, confirm that Play is running, the server Script is enabled under ServerScriptService, all generated lines were copied, and Output has no errors. Objects are placed at the coordinates above rather than relative to the player. A custom `build 5 parts` program creates overlapping, unanchored parts by default; add positions and anchoring as the demo does.

Reference: Roblox's official [script introduction](https://create.roblox.com/docs/tutorials/use-case-tutorials/scripting/basic-scripting/intro-to-scripting), [Workspace overview](https://create.roblox.com/docs/workspace), and [BasePart API](https://create.roblox.com/docs/reference/engine/classes/BasePart).
