using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Hogwarts.EditorTools
{
    /// <summary>
    /// Headless screenshots for self-review. Builds the world in an empty edit-mode scene, places a camera (and optionally Harry
    /// posed from an animation clip) for each shot in StreamingAssets/world/shots.json and renders PNGs to docs/shots/&lt;round&gt;/.
    ///   Unity.exe -batchmode -projectPath P -executeMethod Hogwarts.EditorTools.ShotTour.RunBatch -shotRound v1 [-shotFilter name]
    /// </summary>
    public static class ShotTour
    {
        [Serializable]
        public class Shot
        {
            public string name;
            public string place = "privet_drive";
            public Vector3 pos, look;
            public float hour = 16.5f, fov = 60f;
            public bool harry;
            public Vector3 harryPos;
            public float harryYaw;
            public string pose = "idle";
            public string hide = "";        // renderer-name fragment to hide (diagnostics)
            public float poseT = 0.2f;
        }

        [Serializable] public class Shots { public Shot[] shots = new Shot[0]; }

        static string Arg(string n)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == n) return a[i + 1];
            return null;
        }

        public static void RunBatch()
        {
            int code = 0;
            try
            {
                if (Arg("-noRebuild") == null) HogwartsMaterials.RebuildAll();
                AssetDatabase.Refresh();
                Run();
            }
            catch (Exception e) { Debug.LogError("[Shots] " + e); code = 2; }
            EditorApplication.Exit(code);
        }

        static void Run()
        {
            string round = Arg("-shotRound") ?? "v";
            string filter = Arg("-shotFilter");
            int w = int.TryParse(Arg("-shotW"), out var ww) ? ww : 1600, h = int.TryParse(Arg("-shotH"), out var hh) ? hh : 900;
            var shots = JsonUtility.FromJson<Shots>(File.ReadAllText(Path.Combine(Application.streamingAssetsPath, "world/shots.json"))).shots;
            if (!string.IsNullOrEmpty(filter)) shots = shots.Where(s => s.name.Contains(filter)).ToArray();

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sun = TimeOfDay.CreateSun();
            var tod = sun.gameObject.AddComponent<TimeOfDay>();
            tod.sun = sun;
            var world = new GameObject("World").AddComponent<WorldLoader>();
            world.Load();

            var camGo = new GameObject("ShotCam");
            var cam = camGo.AddComponent<Camera>();
            cam.nearClipPlane = 0.1f; cam.farClipPlane = 600f;
            PostFx.Create(cam);

            // Harry (posed from a clip; no Animator ticking in edit mode)
            var harryRoot = new GameObject("Harry");
            var model = HarryModel.Build(harryRoot.transform);
            var clips = AssetDatabase.LoadAllAssetsAtPath("Assets/Resources/Characters/Harry.fbx").OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__")).ToArray();

            string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "docs", "shots", round));
            Directory.CreateDirectory(outDir);
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
            camGo.transform.position = new Vector3(0, 2, -20);
            camGo.transform.rotation = Quaternion.identity;
            cam.targetTexture = rt;
            cam.Render();
            cam.Render();
            int n = 0;
            foreach (var s in shots)
            {
                var place = world.World.Find(s.place);
                Vector3 o = place != null ? place.origin : Vector3.zero;
                tod.SetHour(s.hour);
                harryRoot.SetActive(s.harry);
                if (s.harry)
                {
                    harryRoot.transform.SetPositionAndRotation(o + s.harryPos, Quaternion.Euler(0, s.harryYaw, 0));
                    var clip = clips.FirstOrDefault(c => c.name.ToLowerInvariant().EndsWith(s.pose)) ?? clips.FirstOrDefault(c => c.name.ToLowerInvariant().Contains(s.pose));
                    var rig = model.transform.Find("HarryRig");
                    if (clip != null && rig != null) clip.SampleAnimation(rig.gameObject, Mathf.Min(s.poseT, clip.length));
                    Debug.Log($"[Shots] pose '{s.pose}' -> clip '{(clip != null ? clip.name : "NULL")}' length {(clip != null ? clip.length : 0f)}");
                    model.Calibrate(true);
                    model.Calibrate(true);
                    model.ForceReskin();
                    foreach (var rr in model.GetComponentsInChildren<Renderer>(true)) if (!string.IsNullOrEmpty(s.hide) && rr.name.Contains(s.hide)) rr.enabled = false;
                }
                camGo.transform.position = o + s.pos;
                camGo.transform.rotation = Quaternion.LookRotation((o + s.look) - camGo.transform.position);
                cam.fieldOfView = s.fov;
                cam.targetTexture = rt;
                Physics.SyncTransforms();
                cam.Render();
                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
                tex.Apply();
                RenderTexture.active = null;
                string file = Path.Combine(outDir, $"{++n:00}_{s.name}.png");
                File.WriteAllBytes(file, tex.EncodeToPNG());
                Debug.Log("[Shots] " + file);
            }
        }
    }
}
