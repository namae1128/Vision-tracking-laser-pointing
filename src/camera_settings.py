"""Validate optional camera settings without changing the tracking controller."""
import math


def exposure_controls(camera, ev):
    if not math.isfinite(ev) or not -8.0 <= ev <= 8.0:
        raise ValueError('Exposure compensation must be within -8..8 EV')
    advertised = camera.camera_controls.get('ExposureValue')
    if advertised is None:
        raise ValueError('This camera does not advertise ExposureValue')
    lo, hi, _ = advertised
    if not lo <= ev <= hi:
        raise ValueError(f'This camera supports exposure compensation {lo}..{hi} EV')
    return {'ExposureValue':float(ev)}
