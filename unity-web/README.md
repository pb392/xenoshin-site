# Team Stellar web build

Files that turn the [Team Stellar Unity project](https://github.com/tmm64/teamStellar-IT286-AD463) into the browser version on
[/projects/stellar.html](https://xenoshin.com/projects/stellar.html). They're kept here so the team's repository doesn't need to change.

* `WebBuild.cs`: command-line build. Shrinks textures for the web only (567 MB → 108 MB) and gzips the result.
* `WebExtras.cs`: extra keys in the web build only (Z crouch, P pause, Backspace back), because browsers keep Ctrl+W and Esc.

Version 1.0 was built from team commit `501faa1` with Unity 6000.6.3f1.

## Releasing a new version

1. In a **separate copy** of the Unity project (the build changes texture import settings), copy `WebBuild.cs` to `Assets/Editor/`
   and `WebExtras.cs` to `Assets/Scripts/`.
2. Build, with Unity closed (needs the Web build module):
   `/Applications/Unity/Hub/Editor/6000.6.3f1/Unity.app/Contents/MacOS/Unity -batchmode -quit -projectPath COPY -buildTarget WebGL -executeMethod WebBuild.Build -webVersion 1.1 -webOut OUT/stellar -logFile build.log`
3. Copy `OUT/stellar/Build/*` over `portfolio/games/stellar/Build/`. GitHub refuses files over 100 MB; `stellar.data.gz` is 98 MB in 1.0.
4. In `portfolio/projects/stellar.html` change the version in both places (`data-version="1.0"` and `Version 1.0`), then push to `main`.
