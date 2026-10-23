# Test the interactive game in Roblox Studio

The M1 five-part scene was reported working in Studio by the user. **M2 Studio execution has not been performed by Codex.** Compiler checks and simulated event tests do not replace this engine test.

1. In PowerShell at `E:\Nirvana`, compile and copy:

   ```powershell
   .\nirvana.cmd check examples\interactive_game.nir
   .\nirvana.cmd build examples\interactive_game.nir --target luau
   Get-Content -Raw -Encoding UTF8 examples\interactive_game.luau | Set-Clipboard
   ```

2. Open a new **Baseplate** place in Roblox Studio. Open **Explorer**, **Properties**, and **Output** from the Studio window/view controls if hidden. Output is where script errors and Nirvana runtime warnings appear; clear filters so server messages are visible.
3. Under **ServerScriptService**, insert a new ordinary **Script**, name it `NirvanaInteractive`, replace its starter contents with the copied code, and ensure it is enabled. Keep unrelated scripts intact. Use a separate new place or disable only your own old Nirvana demo script while testing.
4. Press **Play** (F5). Find the red anchored part named `danger` in Workspace. Its size is **12, 1, 12**, position **0, 0.5, -14**. It is a short walk from the default Baseplate spawn. Select it and press F in the viewport to focus if needed.
5. Wait for the spawn ForceField/shield to disappear, then walk onto the red platform. The script intentionally uses Roblox's TakeDamage API, which respects that shield. With normal starting Health 100 and MaxHealth 100, the expected sequence is **100 → 80 immediately → 90 after about two seconds**.
6. Inspect the current player's **Character → Humanoid → Health** in Explorer/Properties, or the health bar. Use the server simulation view when inspecting server state. Output should show no `Nirvana` errors/warnings during this normal sequence. Default Roblox health regeneration may increase health later.
7. Several limbs contacting the platform quickly should still cause one damage cycle for that player. Contacts are ignored while the handler waits and for one second after it finishes. Step off, wait until that lock expires, then step on again to see another cycle. Standing/moving on the platform can produce later new contacts; the cooldown prevents rapid spam, not all future damage.
8. Optional: start a local test with two clients using Studio's server/client testing controls. Each player should have an independent damage/heal cycle. Reset a character during the two-second wait: an old pending heal must not affect the newly spawned character. Loose parts or NPCs should not be treated as players.
9. Press **Stop**. Edit the `.nir` file, rebuild, replace only `NirvanaInteractive`'s contents, and Play again. Runtime-created objects are inspected during Play.

The independent numeric exercise repeats an action five times, checks a compound condition, and leaves its internal score at 5. It does not change platform behavior or player damage and does not print a score UI. To inspect it, set a debugger breakpoint on the generated `if`/assignment lines marked by `-- Nirvana line …`; the numeric variable is `_nv_v1` in this example.

Romanian alternative:

```powershell
.\nirvana.cmd build examples\interactive_game-ro.nir --language ro --target luau
Get-Content -Raw -Encoding UTF8 examples\interactive_game-ro.luau | Set-Clipboard
```

The generated scene and logic are equivalent; identifiers such as `danger` and `score` are intentionally preserved.

If damage is absent, check the spawn shield first, then Script location/enabled state, the current Humanoid Health, and Output. The red part must be reached physically; changing a character's coordinates directly may not reproduce normal physics touch events. If a computed amount/wait is invalid, Output includes the original Nirvana line. After any handler error, the debounce releases after its one-second cooldown.

Official API references: [collisions and touch debounce](https://create.roblox.com/docs/workspace/collisions), [Humanoid damage/health](https://create.roblox.com/docs/reference/engine/classes/Humanoid), [ForceField behavior](https://create.roblox.com/docs/reference/engine/classes/ForceField), [Players](https://create.roblox.com/docs/reference/engine/classes/Players), [task scheduling](https://create.roblox.com/docs/reference/engine/libraries/task).
