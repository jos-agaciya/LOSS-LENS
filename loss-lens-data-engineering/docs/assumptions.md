# Assumptions and Limitations

1. Billing values are reported energy in kWh; the pipeline does not infer their accuracy.
2. Uniform proration is a documented fallback when no suitable profile exists.
3. Weekday profile weights are relative weights. They must sum to a positive total and are not inferred from real utility behaviour.
4. A 90-day or 60-day window may be configured by the caller. It does not affect conservation when windows cover the complete period exactly.
5. Catch-up ambiguity is preserved for manual review rather than silently distributed.
6. Historical topology is resolved only against `valid_from` and `valid_to`.
7. Mapping residuals must originate from Nithesh's reconciliation module; LOSS-LENS does not generate or invent them.
8. Mapping warnings indicate data-quality investigation requirements, not theft.
9. Real utility data was unavailable in the inspected workspace. The supplied fixtures are synthetic.
10. Feeder input energy and downstream reconciliation are outside this module.
