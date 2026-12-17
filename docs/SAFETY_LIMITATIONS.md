# Safety limitations
Only connected participants are visible. GPS cannot establish lanes, road identity or obstacle presence. Network delay and inaccurate positions invalidate hazard estimates. An empty radar never means an empty road. Simulator traffic must be isolated. Use stationary devices and synthetic scenarios; do not test dangerous highway situations.

The hazard engine uses configurable, uncertainty-gated heuristics; it is not automotive validation. Opposed moving headings are deliberately suppressed, including true head-on cases. Performance goals (100+ vehicles, sub-500 ms delivery) remain unmeasured.
