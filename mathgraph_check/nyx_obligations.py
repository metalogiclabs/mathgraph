"""Finite diagnostic facets and exact missing mission-owner inputs.

These diagnostics never supply a support route for any of the five mission
obligations. The original inventory and expectation text remain unchanged.
"""
FACETS = {
 'epoch_residuals_for_eight_fractions': 'mission-precision-budget',
 'circular_two_body_quarter_period': 'propagated-physics',
 'dry_and_propellant_mass_roundtrip': 'mass-and-attitude',
 'nonfinite_cartesian_values_preserved_or_refused': 'nonfinite-input-policy',
 'time_frame_and_cartesian_transport': 'mission-runtime-binding'}
OWNER_INPUTS = {
 'mission-precision-budget': 'Owner must identify mission phase and consumer, authoritative time scale and synchronization/leap-second policy, maximum allowed timestamp/position/velocity errors, and an attributable approval/reference for those budgets.',
 'propagated-physics': 'Owner must provide initial-state domain and uncertainty, force/environment models and ephemerides, propagation horizon, maneuvers/events, reference truth and permitted position/velocity error. The circular two-body fixture is not a mission model.',
 'mass-and-attitude': 'Owner must specify required dry/propellant/extra mass fields and units, depletion/configuration policy, and attitude representation, frame, quaternion ordering/handedness, normalization and error budget. This profile has no mission attitude interface.',
 'nonfinite-input-policy': 'Owner must decide per field/API whether NaN and signed infinity are rejected, preserved or handled by a declared fallback; specify diagnostics, downstream consumers, failure containment and recovery. Preserve-or-refuse classification is not approval of either behavior.',
 'mission-runtime-binding': 'Owner must supply the actual sensor/message-to-state and requirement-to-monitor mappings, units, reference frames and transformations, clock origin/time scale, sample/latency/staleness limits, deployment configuration and end-to-end traces.'}


def diagnostics(native, classify):
 rows=classify(native.get('returncode'),native.get('stdout',''),FACETS)
 return {name: {'parent_obligation':parent,'status':rows.get(name,'UNKNOWN'),
                'reference':'native/owner_facets.json',
                'boundary':'Selected diagnostic only; does not discharge the mission obligation.'}
         for name,parent in FACETS.items()}


def verdict(statuses):
 return 'FAIL' if 'FAIL' in statuses else 'UNKNOWN' if 'UNKNOWN' in statuses else 'PASS'
