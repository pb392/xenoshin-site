using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

// Command-line web build: Unity -batchmode -quit -buildTarget WebGL -executeMethod WebBuild.Build -webVersion 1.0 -webOut <folder>
public static class WebBuild
{
    static string Arg(string name, string fallback)
    {
        string[] a = System.Environment.GetCommandLineArgs();
        int i = System.Array.IndexOf(a, name);
        return i >= 0 && i + 1 < a.Length ? a[i + 1] : fallback;
    }

    // Smaller textures for the web only (a WebGL override; other platforms keep the originals). Full-size textures make
    // a 567 MB download and need more memory than a browser gives a page.
    static void ShrinkTextures()
    {
        EditorSettings.refreshImportMode = AssetDatabase.RefreshImportMode.OutOfProcessPerQueue; // import in parallel
        var roots = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path)
            .Concat(AssetDatabase.GetAllAssetPaths().Where(p => p.StartsWith("Assets/") && p.Contains("/Resources/") && !AssetDatabase.IsValidFolder(p)));
        var changed = new List<string>();
        foreach (string path in AssetDatabase.GetDependencies(roots.ToArray(), true))
        {
            if (!path.StartsWith("Assets/") || !(AssetImporter.GetAtPath(path) is TextureImporter t)) continue;
            string name = path.ToLowerInvariant();
            bool ui = t.textureType == TextureImporterType.Sprite || name.Contains("ui&ux");
            bool detail = t.textureType == TextureImporterType.NormalMap || name.Contains("metallic") || name.Contains("normal")
                || name.Contains("roughness") || name.Contains("occlusion") || name.Contains("height");
            int size = Mathf.Min(t.maxTextureSize, ui ? 2048 : detail ? 512 : 1024);
            TextureImporterPlatformSettings web = t.GetPlatformTextureSettings("WebGL");
            if (web.overridden && web.maxTextureSize == size && web.crunchedCompression) continue;
            web.overridden = true;
            web.maxTextureSize = size;
            web.format = TextureImporterFormat.Automatic;
            web.textureCompression = TextureImporterCompression.Compressed;
            web.crunchedCompression = true;
            web.compressionQuality = 60;
            t.SetPlatformTextureSettings(web);
            EditorUtility.SetDirty(t);
            AssetDatabase.WriteImportSettingsIfDirty(path);
            changed.Add(path);
        }
        Debug.Log($"WEBBUILD shrinking {changed.Count} textures");
        AssetDatabase.Refresh();
    }

    public static void Build()
    {
        ShrinkTextures();
        PlayerSettings.bundleVersion = Arg("-webVersion", "1.0");
        PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
        PlayerSettings.WebGL.decompressionFallback = false;
        PlayerSettings.WebGL.dataCaching = true;
        PlayerSettings.WebGL.nameFilesAsHashes = false;
        PlayerSettings.WebGL.template = "APPLICATION:Minimal";

        BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
        {
            scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
            locationPathName = Arg("-webOut", "WebOut/stellar"),
            target = BuildTarget.WebGL,
            targetGroup = BuildTargetGroup.WebGL,
        });
        Debug.Log($"WEBBUILD result={report.summary.result} errors={report.summary.totalErrors} size={report.summary.totalSize}");
        if (report.summary.result != BuildResult.Succeeded) EditorApplication.Exit(1);
    }
}
