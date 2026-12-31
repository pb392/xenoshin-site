// Loads the Team Stellar web build when the visitor presses Play (not before: it's a large download).
(() => {
  const box = document.getElementById("game");
  const canvas = document.getElementById("game-canvas");
  const play = document.getElementById("game-play");
  const full = document.getElementById("game-full");
  const bar = document.getElementById("game-bar");
  const status = document.getElementById("game-status");
  const base = "/games/stellar/Build/stellar";
  const version = box.dataset.version;
  let running = false;

  function fail(message) {
    status.textContent = message;
    bar.hidden = true;
    play.hidden = false;
    play.disabled = false;
  }

  function start() {
    play.disabled = true;
    play.hidden = true;
    bar.hidden = false;
    status.textContent = "Loading…";
    const script = document.createElement("script");
    script.src = base + ".loader.js";
    script.onerror = () => { script.remove(); fail("The game couldn't be downloaded. Check your connection and try again."); };
    script.onload = () => {
      createUnityInstance(canvas, {
        dataUrl: base + ".data.gz",
        frameworkUrl: base + ".framework.js.gz",
        codeUrl: base + ".wasm.gz",
        streamingAssetsUrl: "/games/stellar/StreamingAssets",
        companyName: "Team Stellar",
        productName: "Team Stellar game",
        productVersion: version,
        autoSyncPersistentDataPath: true, // keeps saved games in this browser
      }, (progress) => {
        bar.value = progress;
        status.textContent = progress < 0.9 ? `Loading… ${Math.round(progress * 100)}%` : "Starting…";
      }).then((instance) => {
        running = true;
        window.stellarGame = instance;
        box.classList.add("running");
        status.textContent = "";
        full.hidden = false;
        canvas.focus();
      }).catch((error) => {
        console.error(error);
        fail("The game couldn't start in this browser. Try a current version of Chrome, Edge or Firefox on a computer.");
      });
    };
    document.body.appendChild(script);
  }

  // Mouse capture. A browser may refuse it (Chrome does for about a second after Esc), and Unity shows an error box if so.
  // Catch the refusal, try again shortly, and otherwise capture on the next click.
  let wanted = false;
  let realEscape = 0;
  const lock = canvas.requestPointerLock.bind(canvas);
  const unlock = document.exitPointerLock.bind(document);
  function capture(tries) {
    if (!wanted || document.pointerLockElement === canvas) return;
    const again = () => { if (tries > 0) setTimeout(() => capture(tries - 1), 700); };
    try { Promise.resolve(lock()).catch(again); } catch { again(); }
  }
  canvas.requestPointerLock = () => { wanted = true; capture(3); };
  document.exitPointerLock = () => { wanted = false; unlock(); };
  canvas.addEventListener("click", () => capture(0));

  // Outside full screen the browser uses Esc to free the mouse and the game never sees the key. Pass it on, so Esc pauses.
  window.addEventListener("keydown", (event) => { if (event.isTrusted && event.code === "Escape") realEscape = Date.now(); }, true);
  document.addEventListener("pointerlockchange", () => {
    if (document.pointerLockElement || !wanted) return;
    wanted = false;
    setTimeout(() => {
      if (Date.now() - realEscape < 400) return;
      const key = { code: "Escape", key: "Escape", keyCode: 27, which: 27, bubbles: true, cancelable: true };
      canvas.dispatchEvent(new KeyboardEvent("keydown", key));
      setTimeout(() => canvas.dispatchEvent(new KeyboardEvent("keyup", key)), 80);
    }, 50);
  });

  play.addEventListener("click", start);

  full.addEventListener("click", async () => {
    await box.requestFullscreen();
    // Where supported (Chrome, Edge), this lets the game use Esc, Tab and Ctrl; hold Esc to leave full screen.
    if (navigator.keyboard && navigator.keyboard.lock) navigator.keyboard.lock().catch(() => {});
    canvas.focus();
  });

  // Ctrl+W is crouch + forward in the game but "close tab" in the browser, so ask first.
  window.addEventListener("beforeunload", (event) => { if (running) event.preventDefault(); });
})();
