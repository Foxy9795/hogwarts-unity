using UnityEngine;
using UnityEngine.InputSystem;

namespace Hogwarts
{
    /// <summary>
    /// Third-person Harry (age 11, about 1.45 m). Camera-relative movement with acceleration, smooth turning, coyote-time jump and
    /// ground-sticking for steps and slopes. V toggles first person. Input System package, keyboard and mouse.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class HarryController : MonoBehaviour
    {
        public const float Height = 1.45f;
        public const float EyeHeight = 1.35f;

        public float walkSpeed = 2.3f;
        public float runSpeed = 4.8f;
        public float accel = 14f;
        public float decel = 18f;
        public float jumpHeight = 1.4f;   // clears a 1.1 m garden hedge
        public float gravity = -22f;
        public float mouseSensitivity = 0.12f;   // degrees per pixel

        public Camera Cam { get; private set; }
        public HarryModel Model { get; private set; }
        public float LookYaw { get; private set; }
        public float LookPitch { get; private set; } = 12f;
        public bool FirstPerson { get; private set; }

        CharacterController cc;
        ThirdPersonCamera rig;
        Vector3 hVel;
        float vVel, coyote, bodyYaw, yawVel;
        bool lookEnabled = true;

        void Awake()
        {
            cc = GetComponent<CharacterController>();
            cc.height = Height;
            cc.radius = 0.26f;
            cc.center = new Vector3(0f, Height * 0.5f, 0f);
            cc.stepOffset = 0.45f;
            cc.slopeLimit = 50f;
            cc.skinWidth = 0.03f;
            cc.minMoveDistance = 0f;

            var camGo = new GameObject("Camera");     // independent of the body so the rig can smooth it
            camGo.tag = "MainCamera";
            Cam = camGo.AddComponent<Camera>();
            camGo.AddComponent<AudioListener>();
            Cam.fieldOfView = 65f;
            Cam.nearClipPlane = 0.12f;
            Cam.farClipPlane = 600f;
            rig = camGo.AddComponent<ThirdPersonCamera>();
            rig.target = this;

            Model = HarryModel.Build(transform);   // real rigged Harry from Resources/Characters/Harry.fbx
            SetLayer(gameObject, 2);                  // Ignore Raycast: the camera spring arm does not hit Harry
        }

        void OnEnable() { SetCursorLocked(true); }
        void OnDestroy() { if (Cam != null) Destroy(Cam.gameObject); }

        static void SetLayer(GameObject go, int layer)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
        }

        /// <summary>Move without the CharacterController fighting the teleport; snaps the camera.</summary>
        public void Teleport(Vector3 pos, float yaw)
        {
            cc.enabled = false;
            transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
            bodyYaw = yaw; LookYaw = yaw; LookPitch = 12f;
            hVel = Vector3.zero; vVel = 0f; yawVel = 0f;
            cc.enabled = true;
            rig.Snap();
            if (lookEnabled) rig.enabled = true;
        }

        public void SetLookEnabled(bool on) { lookEnabled = on; rig.enabled = on; }

        static void SetCursorLocked(bool locked)
        {
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }

        void Update()
        {
            var kb = Keyboard.current;
            var mouse = Mouse.current;
            if (kb == null || !lookEnabled) return;
            float dt = Time.deltaTime;

            if (kb.escapeKey.wasPressedThisFrame) SetCursorLocked(Cursor.lockState != CursorLockMode.Locked);
            if (Cursor.lockState != CursorLockMode.Locked && mouse != null && mouse.leftButton.wasPressedThisFrame) SetCursorLocked(true);
            if (kb.vKey.wasPressedThisFrame) FirstPerson = !FirstPerson;

            if (mouse != null && Cursor.lockState == CursorLockMode.Locked)
            {
                Vector2 d = mouse.delta.ReadValue() * mouseSensitivity;
                LookYaw += d.x;
                LookPitch = Mathf.Clamp(LookPitch - d.y, FirstPerson ? -85f : -30f, FirstPerson ? 85f : 60f);
            }

            float h = (kb.dKey.isPressed ? 1f : 0f) - (kb.aKey.isPressed ? 1f : 0f);
            float v = (kb.wKey.isPressed ? 1f : 0f) - (kb.sKey.isPressed ? 1f : 0f);
            var yawRot = Quaternion.Euler(0f, LookYaw, 0f);
            Vector3 wish = yawRot * new Vector3(h, 0f, v);
            if (wish.sqrMagnitude > 1f) wish.Normalize();
            float speed = kb.leftShiftKey.isPressed ? runSpeed : walkSpeed;
            Vector3 target = wish * speed;
            float rate = target.sqrMagnitude > 0.01f ? accel : decel;
            hVel = Vector3.MoveTowards(hVel, target, rate * dt);

            // body orientation: face the move direction smoothly (third person) or the view (first person)
            float desiredYaw = FirstPerson ? LookYaw : (hVel.sqrMagnitude > 0.04f ? Mathf.Atan2(hVel.x, hVel.z) * Mathf.Rad2Deg : bodyYaw);
            bodyYaw = Mathf.SmoothDampAngle(bodyYaw, desiredYaw, ref yawVel, FirstPerson ? 0.02f : 0.09f);
            transform.rotation = Quaternion.Euler(0f, bodyYaw, 0f);

            bool grounded = cc.isGrounded;
            coyote = grounded ? 0.12f : coyote - dt;
            if (grounded && vVel < 0f) vVel = -4f;                       // stick to steps and slopes going down
            if (kb.spaceKey.wasPressedThisFrame && coyote > 0f) { vVel = Mathf.Sqrt(jumpHeight * -2f * gravity); coyote = 0f; }
            vVel += gravity * dt;

            cc.Move((hVel + Vector3.up * vVel) * dt);
            Model.SetMotion(Mathf.Clamp01(hVel.magnitude / runSpeed), cc.isGrounded || coyote > 0f);
        }
    }
}
