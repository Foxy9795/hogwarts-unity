using UnityEngine;

namespace Hogwarts
{
    /// <summary>Over-the-shoulder spring-arm camera. Y-follow and boom length are smoothed so steps, kerbs and slopes do not jerk the view.</summary>
    public class ThirdPersonCamera : MonoBehaviour
    {
        public HarryController target;
        public float distance = 3.0f;
        public float shoulder = 0.35f;
        public float pivotHeight = 1.3f;
        public float radius = 0.22f;

        float smoothY, yVel, curDist = 3f, distVel;
        Vector3 posVel;
        bool snap = true;

        public void Snap() { snap = true; }

        void LateUpdate()
        {
            if (target == null) return;
            var cam = target.Cam.transform;
            var rot = Quaternion.Euler(target.LookPitch, target.LookYaw, 0f);
            Vector3 basePos = target.transform.position;

            if (snap) { smoothY = basePos.y; yVel = 0f; curDist = distance; }
            smoothY = Mathf.SmoothDamp(smoothY, basePos.y, ref yVel, 0.12f);

            if (target.FirstPerson)
            {
                cam.SetPositionAndRotation(new Vector3(basePos.x, smoothY + HarryController.EyeHeight, basePos.z) + rot * Vector3.forward * 0.1f, rot);
                target.Model.SetVisible(false);
                snap = false;
                return;
            }

            Vector3 pivot = new Vector3(basePos.x, smoothY + pivotHeight, basePos.z) + rot * Vector3.right * shoulder;
            Vector3 back = rot * Vector3.back;
            float want = distance;
            if (Physics.SphereCast(pivot, radius, back, out var hit, distance + 0.2f, ~(1 << 2), QueryTriggerInteraction.Ignore))
                want = Mathf.Max(0.35f, hit.distance - 0.1f);
            // pull in fast when something is behind us, ease back out slowly
            curDist = want < curDist ? want : Mathf.SmoothDamp(curDist, want, ref distVel, 0.35f);
            if (snap) curDist = want;

            cam.SetPositionAndRotation(pivot + back * curDist, rot);
            target.Model.SetVisible(curDist > 0.9f);
            snap = false;
        }
    }
}
