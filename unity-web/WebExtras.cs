#if UNITY_WEBGL && !UNITY_EDITOR
using UnityEngine;
using UnityEngine.InputSystem;

// Web build only: extra keys for actions whose usual key a browser keeps for itself.
//  - Crouch is Left Ctrl, and Ctrl+W (crouch while walking forward) closes the tab on Windows and Linux: Z also crouches.
//  - The browser uses Esc to free the mouse, so the game may not see it: P also pauses, Backspace also goes back.
public static class WebExtras
{
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    private static void AddKeys()
    {
        InputActionAsset actions = InputSystem.actions;
        if (actions == null) return;
        actions.Disable(); // bindings can't be added while the actions are on
        Add(actions, "Player/Crouch", "<Keyboard>/z");
        Add(actions, "Player/Pause", "<Keyboard>/p");
        Add(actions, "UI/Cancel", "<Keyboard>/backspace");
        actions.Enable();
    }

    private static void Add(InputActionAsset actions, string action, string key)
    {
        InputAction found = actions.FindAction(action);
        if (found != null) found.AddBinding(key, groups: "Keyboard&Mouse");
        else Debug.LogWarning("WebExtras: no action " + action);
    }
}
#endif
