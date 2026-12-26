using System.Collections.Generic;
using UnityEngine;

namespace Hogwarts
{
    /// <summary>
    /// Fall-through guard: raycasts down from every spawn point (and a grid around it) and reports points with no ground.
    /// Run after the world is built (GameBootstrap has Awake'd). Returns the failures; an empty list means pass.
    /// </summary>
    public static class FloorScan
    {
        const float StartHeight = 3f;
        const float MaxDrop = 6f;      // ground further than this below the spawn counts as a hole
        const float MaxStep = 1.0f;    // grid neighbours differing more than this are suspicious

        public static List<string> Run(WorldData world, float gridRadius = 4f, float gridStep = 2f)
        {
            var failures = new List<string>();
            foreach (var place in world.places)
            {
                foreach (var s in place.spawns)
                {
                    Vector3 basePos = place.origin + s.pos;
                    if (!Probe(basePos, out float groundY))
                    {
                        failures.Add($"{place.id}/{s.id}: no ground below spawn {basePos}");
                        continue;
                    }
                    if (basePos.y - groundY > MaxDrop || groundY - basePos.y > StartHeight)
                        failures.Add($"{place.id}/{s.id}: ground at y={groundY:0.00}, spawn y={basePos.y:0.00}");

                    for (float dx = -gridRadius; dx <= gridRadius; dx += gridStep)
                    for (float dz = -gridRadius; dz <= gridRadius; dz += gridStep)
                    {
                        var p = basePos + new Vector3(dx, 0f, dz);
                        if (!Probe(p, out float y))
                            failures.Add($"{place.id}/{s.id}: hole at {p}");
                        else if (Mathf.Abs(y - groundY) > MaxStep)
                            failures.Add($"{place.id}/{s.id}: step {y - groundY:0.00} m at {p}");
                    }
                }
            }
            return failures;
        }

        static bool Probe(Vector3 around, out float groundY)
        {
            var origin = new Vector3(around.x, around.y + StartHeight, around.z);
            if (Physics.Raycast(origin, Vector3.down, out var hit, StartHeight + MaxDrop + 20f, ~0, QueryTriggerInteraction.Ignore))
            {
                groundY = hit.point.y;
                return true;
            }
            groundY = 0f;
            return false;
        }
    }
}
