from .knowledge import NAMES
MODE_STYLE={
 'curious':'We will understand the idea, not just memorize a step.',
 'exam':'We will prioritize the highest-impact gap and keep this exam-efficient.',
 'rescue':'We will trace backward until we find something solid, then rebuild upward.'
}
def build_reply(message,target,gap,mode):
    g=NAMES.get(gap,gap); t=NAMES.get(target,target)
    return f"You’re asking about {t}. I don’t want to dump a solution on you yet. My current hypothesis is that {g} may be the smallest foundational gap blocking this. {MODE_STYLE.get(mode,MODE_STYLE['curious'])} Quick check: explain {g} in your own words, or give me one example. I’ll use that evidence to decide whether to stay here or move one step deeper."
