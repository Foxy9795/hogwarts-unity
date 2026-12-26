using System;
using System.Collections;
using System.IO;
using UnityEngine;

namespace Hogwarts
{
    [Serializable]
    public class TourShot
    {
        public string name;
        public string place;        // place id; pos is relative to its origin
        public Vector3 pos;
        public Vector3 look;        // relative to the place origin
        public float hour = -1f;    // negative = leave as is
        public float fov = 60f;
    }

    [Serializable]
    public class TourData { public TourShot[] shots = Array.Empty<TourShot>(); }

    /// <summary>
    /// Visits each shot in StreamingAssets/world/tour.json and writes PNGs to docs/critic/&lt;round&gt;/ for the critic loop.
    /// Add to the bootstrap object, or launch with -hogwartsTour rNN. Quits the player after the last shot when -hogwartsQuit is set.
    /// </summary>
    public class TourCamera : MonoBehaviour
    {
        public string round = "r01";
        public int width = 1920, height = 1080;

        IEnumerator Start()
        {
            string argRound = Arg("-hogwartsTour");
            bool editorOptIn = false;
#if UNITY_EDITOR
            editorOptIn = UnityEditor.EditorPrefs.GetBool("Hogwarts.RunTour", false);
#endif
            if (argRound == null && !editorOptIn) { Destroy(this); yield break; }
            if (argRound != null) round = argRound;

            var boot = GameBootstrap.Instance;
            string path = Path.Combine(Application.streamingAssetsPath, "world/tour.json");
            if (boot == null || !File.Exists(path)) { Debug.LogWarning("[Tour] no bootstrap or tour.json"); yield break; }
            var tour = JsonUtility.FromJson<TourData>(File.ReadAllText(path));

            string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "..", "docs", "critic", round));
            Directory.CreateDirectory(outDir);

            var cam = boot.Harry.Cam;
            boot.Harry.SetLookEnabled(false);
            int i = 0;
            foreach (var shot in tour.shots)
            {
                var place = boot.World.World.Find(shot.place);
                if (place == null) { Debug.LogError($"[Tour] unknown place {shot.place}"); continue; }

                boot.Harry.Teleport(place.origin + shot.pos - Vector3.up * HarryController.EyeHeight, 0f);
                cam.transform.position = place.origin + shot.pos;
                cam.transform.rotation = Quaternion.LookRotation((place.origin + shot.look) - cam.transform.position);
                cam.fieldOfView = shot.fov;
                boot.Time.SetHour(shot.hour >= 0f ? shot.hour : place.hour);

                yield return new WaitForSeconds(0.5f);
                yield return new WaitForEndOfFrame();
                string file = Path.Combine(outDir, $"{++i:00}_{shot.name}.png");
                ScreenCapture.CaptureScreenshot(file);
                Debug.Log("[Tour] saved " + file);
                yield return new WaitForSeconds(0.2f);
            }

            cam.fieldOfView = 70f;
            boot.GoTo(boot.World.World.startPlace);
            boot.Harry.SetLookEnabled(true);
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-hogwartsQuit") >= 0)
                Application.Quit();
        }

        static string Arg(string name)
        {
            var args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++) if (args[i] == name) return args[i + 1];
            return null;
        }
    }
}
