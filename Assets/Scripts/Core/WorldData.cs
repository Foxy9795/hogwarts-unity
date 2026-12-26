using System;
using UnityEngine;

namespace Hogwarts
{
    // Unity convention only: x east, y up, z north. Metres. Yaw in degrees about +y (0 = facing +z).

    [Serializable]
    public class SpawnData
    {
        public string id = "default";
        public Vector3 pos;      // relative to the place origin
        public float yaw;
    }

    [Serializable]
    public class BlockData
    {
        // Greybox block used until a real prefab exists. Centre position, size, colour as hex (#RRGGBB).
        public string name = "block";
        public Vector3 pos;
        public Vector3 size = Vector3.one;
        public float yaw;
        public string color = "#7a7468";
    }

    [Serializable]
    public class NpcData
    {
        public string id;
        public string prefab;    // Resources path, e.g. "Characters/Dursley"
        public Vector3 pos;
        public float yaw;
        public string animation; // idle / walk / sit ...
    }

    [Serializable]
    public class LightData
    {
        public string kind;      // "point" or "spot"
        public float[] pos;      // relative to the place origin, Unity axes
        public float[] dir;
        public float[] color;
        public float intensity;
        public float range;
        public float angle;
    }

    [Serializable]
    public class PropData
    {
        public string prefab;    // Resources path
        public float[] pos;      // relative to the place origin, Unity axes
        public float yaw;
    }

    [Serializable]
    public class PropsFile { public PropData[] props = Array.Empty<PropData>(); }

    [Serializable]
    public class LightsFile { public LightData[] lights = Array.Empty<LightData>(); }

    [Serializable]
    public class PlaceData
    {
        public string id;
        public string name;
        public Vector3 origin;           // world position of the place
        public float groundSize = 200f;  // flat greybox ground (0 = none; real prefabs bring their own)
        public string groundColor = "#4b5a3a";
        public string prefab;            // Resources path of the real environment prefab (optional)
        public string propsFile;         // StreamingAssets-relative JSON of prefab instances (cars etc.)
        public string lightsFile;        // StreamingAssets-relative JSON from the Blender generator (optional)
        public float hour = 12f;         // default time of day
        public SpawnData[] spawns = Array.Empty<SpawnData>();
        public BlockData[] blocks = Array.Empty<BlockData>();
        public NpcData[] npcs = Array.Empty<NpcData>();
    }

    [Serializable]
    public class WorldData
    {
        public string startPlace;
        public PlaceData[] places = Array.Empty<PlaceData>();

        public PlaceData Find(string id)
        {
            foreach (var p in places) if (p.id == id) return p;
            return null;
        }
    }

    public static class ColorUtil
    {
        static readonly System.Collections.Generic.Dictionary<(Color, float), Material> cache =
            new System.Collections.Generic.Dictionary<(Color, float), Material>();

        /// <summary>Cached URP/Lit colour material for runtime-built props.</summary>
        public static Material Mat(Color c, float smoothness)
        {
            if (cache.TryGetValue((c, smoothness), out var m) && m != null) return m;
            var sh = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            m = new Material(sh);
            if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", c);
            m.color = c;
            if (m.HasProperty("_Smoothness")) m.SetFloat("_Smoothness", smoothness);
            cache[(c, smoothness)] = m;
            return m;
        }

        public static Color Hex(string hex, Color fallback)
        {
            return ColorUtility.TryParseHtmlString(hex, out var c) ? c : fallback;
        }
    }
}
