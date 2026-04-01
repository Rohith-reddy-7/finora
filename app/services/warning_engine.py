def generate_warning(predicted, budget):
    if budget <= 0:
        return "No budget set."

    if predicted >= budget:
        return "⚠️ You are likely to exceed your budget next month."
    elif predicted >= 0.85 * budget:
        return "⚠️ You are approaching your budget limit."
    return "✅ Spending is under control."
