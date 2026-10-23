# Manual verification — M3 Interactive Score Button

**Evidence:** the user reports that the original interactive score button worked in Roblox Studio. This agent has not independently executed Studio. New continuation features, two-client checks and the full protocol below still need recorded engine verification. Python, standalone Luau, host simulations and browser results are separate evidence.

1. Open a separate Baseplate place in Roblox Studio. Enable Explorer, Properties and Output. Insert an ordinary enabled server **Script** under **ServerScriptService**. Keep unrelated work intact.
2. In `E:\Nirvana`, build the delivered English program:

   ```powershell
   .\nirvana.cmd build examples\interactive_score_button.nir
   # Run this copy command only after build reports success.
   Get-Content -Raw -Encoding UTF8 examples\interactive_score_button.luau | Set-Clipboard
   ```

   Replace the whole test Script, including the header, helper functions and final parenting statement. Or select **Interactive Score Button** in the browser, load it, compile, then use **Copy Entire Luau**.
3. Start Play. Confirm an anchored Part named ScoreButton has Size `(6,1,6)` and Position `(0,3,-8)`. Its child Interaction must be a ProximityPrompt with KeyboardKeyCode E, HoldDuration 0 and MaxActivationDistance 12 for the delivered disk example. Check ActionText/ObjectText in Properties.
4. Expand your Player under Players. Confirm exactly one Folder named **leaderstats**, containing one **IntValue** named **Score**, initially 0. Confirm Score is visible in Roblox's player list. If the list is hidden, enable it and inspect the actual Value as a separate check.
5. Approach the button and press/release E. Score should become 10. Wait over one second and repeat: 20, then 30. Activations during the handler/cooldown should not produce extra awards. Output should have no Nirvana errors for valid interactions.
6. Stop and start a local server with **two clients** using Studio's Test tools. Both scores start at 0. Activate with client A twice, waiting over one second between activations: A=20, B=0. Activate with B once: A=20, B=10. Inspect values on the server as well as each player list.
7. Reset A's character. Score must stay 20 after respawn; another valid interaction makes it 30. Stop one client and join a fresh client: its score starts at 0. Check that the departing player's owned folder/values are removed and the other player's score is unchanged.
8. While testing, disable Interaction on the server; it should not award points. Re-enable it. Destroy ScoreButton on the server; its prompt disappears and further callbacks must not award points or produce stale-object errors. Normal distance behavior should suppress distant interactions. These checks do not simulate a malicious client or establish universal cheat resistance.
9. For delayed-context checks, insert `wait 2 seconds` before the score increase in Nirvana, rebuild, replace the whole Script, and restart Play. Trigger, then reset/leave/destroy the prompt during that wait. The delayed operation must not change a replacement character's/player's score or award through the destroyed prompt. Recompile the unmodified example afterwards.
10. Repeat the normal single-/two-client checks with Romanian:

    ```powershell
    .\nirvana.cmd build examples\interactive_score_button-ro.nir --language ro
    Get-Content -Raw -Encoding UTF8 examples\interactive_score_button-ro.luau | Set-Clipboard
    ```

Record Nirvana version, Studio version, language, Script location, actual Score readings, number of clients, joins/leaves/resets, and complete Output. Mark each observation passed/failed/not tested. Do not turn a successful build or simulated assertion into a Studio result.

Troubleshooting: check that the whole generated program was pasted, the Script is server-side and enabled, the Player has a living character and HumanoidRootPart, the Part is under Workspace, the prompt is enabled, and the declared stat name is exactly `Score`. Duplicate names/classes from other scripts intentionally cause diagnostics. Scores are session-only; quitting does not save them.

## Continuation acceptance — not executed by this agent

1. Build `examples/systems_sprint.nir` (or `systems_sprint-ro.nir --language ro`) and paste the entire Luau into a fresh server Script. Start Play. Confirm the quoted Part name is exactly `Score Button`, key E, HoldDuration 1.5 and one leaderstats Score per player.
2. Hold/release early: Output shows Ready/Released, with no score award. Complete the hold: score becomes 10, the Part turns green/Neon, and restores red/Plastic after roughly 0.3 seconds. Confirm it remains anchored at `(0,3,-8)`.
3. Repeat after one second; verify accumulation. At current Score 50 through 100 inclusive, the next reward is 11; above 100 it is 10 and Output includes Expert. Inspect server Value objects, not only visual text.
4. Use two clients. Verify independent scores, independent completion cooldowns, and continued operation through respawn/join/leave. Appearance is shared; overlapping players can overwrite snapshots. Record this known last-writer behavior rather than asserting atomic restoration.
5. Change cooldown to `0 seconds`, rebuild/restart, complete twice promptly and verify both awards after each handler finishes. Change it to `3 seconds`, rebuild/restart, and verify early repeats by the same player are ignored while another player still succeeds. With a `wait 0.5 seconds` inserted in the completion body, zero must still lock that player while the body yields.
6. Test a decimal wait and nested after inside a helper function/event. Verify the immediate caller proceeds, delayed messages arrive later, and respawn/departure/destruction invalidates delayed player effects. Do not expect precise frame timing or automatic cancellation of ordinary output.
7. Build/paste `interop_tour.nir` and its Romanian counterpart. Verify the Door position/color/Neon material and Output with Workspace.Door, Players, HELLO world!, and 5. Try replacing Neon with Studs: a compiler/runtime diagnostic must identify it as unsupported, with no arbitrary API access.
8. Separately compile the recursive-function and bad-index examples from the guides/tests; in a disposable test place verify source-line budget/type errors, and that another valid interaction still works. Do not weaken budgets for testing.

Record actual Studio version, Script location, language, clients, observations and Output for each step. New features remain **Partial / needs verification in Studio** until those records exist. Browser manual Luau edits are unchecked; use untouched generated output for this acceptance protocol.
