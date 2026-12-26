import bpy, addon_utils
try:
    from bl_ext.user_default.mpfb.services.locationservice import LocationService as L
except Exception as e:
    print('import fail', e)
    import sys
    print([m for m in sys.modules if 'mpfb' in m][:5])
else:
    print('USERDATA', L.get_user_data(), 'CONFIG', L.get_user_config(), 'HOME', L.get_user_home())
