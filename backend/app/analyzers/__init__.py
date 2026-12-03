"""One module per SEO metric. Each exposes analyze(ctx) -> (metric_dict, issues).
The metric dict holds human-readable results; its "facts" part is what the scoring engine uses."""
