using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Hogwarts
{
    /// <summary>
    /// Builds the world from StreamingAssets/world/places.json. Each place is a root GameObject at its origin
    /// containing an optional real prefab (Resources), a greybox ground, greybox blocks and NPCs.
    /// </summary>
    public class WorldLoader : MonoBehaviour
    {
        public const string WorldFile = "world/places.json";

        public WorldData World { get; private set; }
        public readonly Dictionary<string, GameObject> PlaceRoots = new Dictionary<string, GameObject>();

        public event Action<PlaceData, GameObject> PlaceLoaded;

        public static string WorldPath => Path.Combine(Application.streamingAssetsPath, WorldFile);

        public static WorldData ReadWorld()
        {
            if (!File.Exists(WorldPath))
                throw new FileNotFoundException("World file missing", WorldPath);
            var world = JsonUtility.FromJson<WorldData>(File.ReadAllText(WorldPath));
            if (world == null || world.places == null || world.places.Length == 0)
                throw new InvalidDataException("World file has no places: " + WorldPath);
            return world;
        }

        public void Load()
        {
            World = ReadWorld();
            foreach (var place in World.places) PlaceRoots[place.id] = BuildPlace(place);
        }

        public bool TryGetSpawn(string placeId, string spawnId, out Vector3 worldPos, out float yaw)
        {
            worldPos = default; yaw = 0f;
            var place = World?.Find(placeId);
            if (place == null || place.spawns.Length == 0) return false;
            SpawnData spawn = place.spawns[0];
            if (!string.IsNullOrEmpty(spawnId))
                foreach (var s in place.spawns) if (s.id == spawnId) { spawn = s; break; }
            worldPos = place.origin + spawn.pos;
            yaw = spawn.yaw;
            return true;
        }

        GameObject BuildPlace(PlaceData place)
        {
            var root = new GameObject("Place_" + place.id);
            root.transform.SetParent(transform, false);
            root.transform.position = place.origin;

            if (!string.IsNullOrEmpty(place.prefab))
            {
                var prefab = Resources.Load<GameObject>(place.prefab);
                if (prefab != null)
                {
                    var inst = Instantiate(prefab, root.transform, false);
                    AddColliders(inst);
                }
                else Debug.LogWarning($"[World] {place.id}: prefab '{place.prefab}' not found in Resources, using greybox.");
            }

            if (!string.IsNullOrEmpty(place.lightsFile)) BuildLights(place, root.transform);
            if (!string.IsNullOrEmpty(place.propsFile)) BuildProps(place, root.transform);

            if (place.groundSize > 0f)
            {
                var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
                ground.name = "Ground";
                ground.transform.SetParent(root.transform, false);
                ground.transform.localScale = new Vector3(place.groundSize, 0.2f, place.groundSize);
                ground.transform.localPosition = new Vector3(0f, -0.1f, 0f); // top face at y = 0
                Paint(ground, ColorUtil.Hex(place.groundColor, new Color(0.29f, 0.35f, 0.23f)));
            }

            foreach (var b in place.blocks)
            {
                var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
                go.name = b.name;
                go.transform.SetParent(root.transform, false);
                go.transform.localPosition = b.pos;
                go.transform.localRotation = Quaternion.Euler(0f, b.yaw, 0f);
                go.transform.localScale = b.size;
                Paint(go, ColorUtil.Hex(b.color, new Color(0.48f, 0.45f, 0.41f)));
            }

            foreach (var n in place.npcs)
            {
                var prefab = string.IsNullOrEmpty(n.prefab) ? null : Resources.Load<GameObject>(n.prefab);
                if (prefab == null)
                {
                    Debug.LogWarning($"[World] {place.id}/{n.id}: NPC prefab '{n.prefab}' not found, skipped.");
                    continue;
                }
                var npc = Instantiate(prefab, root.transform, false);
                npc.name = "NPC_" + n.id;
                npc.transform.localPosition = n.pos;
                npc.transform.localRotation = Quaternion.Euler(0f, n.yaw, 0f);
            }

            PlaceLoaded?.Invoke(place, root);
            return root;
        }

        /// <summary>
        /// Adds colliders to the imported street: mesh colliders for solid geometry, one box for any huge slab (the ground),
        /// none for leaf cards, road paint, signs and glass (thousands of quads would block Harry and the camera).
        /// </summary>
        static void AddColliders(GameObject inst)
        {
            int solid = 0, boxes = 0;
            foreach (var mf in inst.GetComponentsInChildren<MeshFilter>(true))
            {
                var r = mf.GetComponent<Renderer>();
                var mesh = mf.sharedMesh;
                if (mesh == null || r == null) continue;
                string n = r.sharedMaterial != null ? r.sharedMaterial.name : "";
                if (n.StartsWith("leaf_") || n.StartsWith("road_") || n.StartsWith("sign_") || n == "car_glass" || n == "glass" || n == "glass_lit") continue;
                if (Mathf.Max(mesh.bounds.size.x, mesh.bounds.size.z) > 200f)
                {
                    var box = mf.gameObject.AddComponent<BoxCollider>();
                    box.center = mesh.bounds.center;
                    box.size = mesh.bounds.size;
                    boxes++;
                }
                else
                {
                    mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mesh;
                    solid++;
                }
            }
            Debug.Log($"[World] colliders: {solid} mesh, {boxes} box");
        }

        static void BuildProps(PlaceData place, Transform parent)
        {
            string path = Path.Combine(Application.streamingAssetsPath, place.propsFile);
            if (!File.Exists(path)) return;
            var pf = JsonUtility.FromJson<PropsFile>(File.ReadAllText(path));
            var holder = new GameObject("Props");
            holder.transform.SetParent(parent, false);
            foreach (var d in pf.props)
            {
                var prefab = Resources.Load<GameObject>(d.prefab);
                if (prefab == null) { Debug.LogWarning("[World] prop prefab missing: " + d.prefab); continue; }
                var go = Instantiate(prefab, holder.transform, false);
                go.transform.localPosition = new Vector3(d.pos[0], d.pos[1], d.pos[2]);
                go.transform.localRotation = Quaternion.Euler(0f, d.yaw, 0f);
                if (d.prefab.StartsWith("Props/tree"))
                {
                    var cap = go.AddComponent<CapsuleCollider>();     // trunk only: Harry walks around it, the canopy is for the eye
                    cap.radius = 0.28f; cap.height = 3.0f; cap.center = new Vector3(0f, 1.5f, 0f);
                }
            }
        }

        static void BuildLights(PlaceData place, Transform parent)
        {
            string path = Path.Combine(Application.streamingAssetsPath, place.lightsFile);
            if (!File.Exists(path)) { Debug.LogWarning($"[World] {place.id}: lights file missing: {path}"); return; }
            var lf = JsonUtility.FromJson<LightsFile>(File.ReadAllText(path));
            var holder = new GameObject("Lights");
            holder.transform.SetParent(parent, false);
            foreach (var d in lf.lights)
            {
                var go = new GameObject(d.kind + "Light");
                go.transform.SetParent(holder.transform, false);
                go.transform.localPosition = new Vector3(d.pos[0], d.pos[1], d.pos[2]);
                var l = go.AddComponent<Light>();
                l.color = new Color(d.color[0], d.color[1], d.color[2]);
                l.intensity = d.intensity;
                l.range = d.range;
                l.shadows = LightShadows.None;
                var nl = go.AddComponent<NightLight>();
                nl.lightComponent = l;
                nl.nightIntensity = d.intensity;
                nl.dayFraction = d.kind == "spot" ? 0f : 0.04f;
                if (d.kind == "spot")
                {
                    l.type = LightType.Spot;
                    l.spotAngle = d.angle;
                    l.innerSpotAngle = d.angle * 0.55f;
                    go.transform.localRotation = Quaternion.LookRotation(new Vector3(d.dir[0], d.dir[1], d.dir[2]));
                }
                else l.type = LightType.Point;
            }
        }

        static void Paint(GameObject go, Color color)
        {
            var r = go.GetComponent<Renderer>();
            // URP/Lit when present, otherwise whatever the primitive came with.
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            var mat = shader != null ? new Material(shader) : new Material(r.sharedMaterial);
            if (mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor", color);
            mat.color = color;
            r.sharedMaterial = mat;
        }
    }
}
