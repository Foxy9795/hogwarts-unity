using System;
using UnityEngine;

namespace Hogwarts
{
    /// <summary>
    /// Put this on an empty GameObject in an otherwise empty scene. It builds the sun, the world and Harry.
    /// Command-line (player builds or `Unity -batchmode`): -hogwartsPlace id, -hogwartsSpawn id, -hogwartsHour h.
    /// </summary>
    public class GameBootstrap : MonoBehaviour
    {
        public string startPlace = "";   // empty = value from places.json
        public string startSpawn = "";
        public float hourOverride = -1f; // negative = use the place's hour

        public WorldLoader World { get; private set; }
        public HarryController Harry { get; private set; }
        public TimeOfDay Time { get; private set; }

        public static GameBootstrap Instance { get; private set; }

        void Awake()
        {
            Instance = this;

            var sun = TimeOfDay.CreateSun();
            Time = sun.gameObject.AddComponent<TimeOfDay>();
            Time.sun = sun;

            var worldGo = new GameObject("World");
            World = worldGo.AddComponent<WorldLoader>();
            World.Load();

            var harryGo = new GameObject("Harry");
            harryGo.tag = "Player";
            harryGo.AddComponent<CharacterController>();
            Harry = harryGo.AddComponent<HarryController>();

            string place = Arg("-hogwartsPlace") ?? (string.IsNullOrEmpty(startPlace) ? World.World.startPlace : startPlace);
            string spawn = Arg("-hogwartsSpawn") ?? startSpawn;
            PostFx.Create(Harry.Cam);
            GoTo(place, spawn, ParseHour(Arg("-hogwartsHour")));
        }

        public void GoTo(string placeId, string spawnId = "", float hour = -1f)
        {
            if (!World.TryGetSpawn(placeId, spawnId, out var pos, out var yaw))
            {
                Debug.LogError($"[Bootstrap] No place/spawn '{placeId}'/'{spawnId}'.");
                return;
            }
            Harry.Teleport(pos + Vector3.up * 0.1f, yaw);
            float h = hour >= 0f ? hour : hourOverride >= 0f ? hourOverride : World.World.Find(placeId).hour;
            Time.SetHour(h);
            Debug.Log($"[Bootstrap] At {placeId}/{spawnId} hour {h:0.0}");
        }

        static string Arg(string name)
        {
            var args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++) if (args[i] == name) return args[i + 1];
            return null;
        }

        static float ParseHour(string s) =>
            s != null && float.TryParse(s, System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture, out var h) ? h : -1f;
    }
}
