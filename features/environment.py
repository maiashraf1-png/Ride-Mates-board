def after_scenario(context, scenario):
    if "tmp" in context:
        context.tmp.cleanup()
