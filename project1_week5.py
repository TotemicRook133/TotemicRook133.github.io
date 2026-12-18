import numpy as np
import scipy.optimize as opt
import control as ct

# 1. Define your Inverted Pendulum's Open-Loop Transfer Function
# (Replace these placeholders with your exact physical system constants)
num = [4.701]  # Replace with your numerator
den = [1, 25.21, -67.18, -931.7]  # Example unstable pendulum model: s^2 - 9 (unstable pole at +3)
G = ct.tf(num, den)


def objective(gains):
    Kp, Ki, Kd = gains

    # Enforce positive gains to keep the optimizer stable
    if Kp < 0 or Ki < 0 or Kd < 0:
        return 1e6

    s = ct.tf('s')
    C = Kp + Ki / s + Kd * s
    sys_cl = ct.feedback(C * G, 1)

    # 2. Simulate the Impulse Response
    t = np.linspace(0, 5, 500)
    t, y = ct.impulse_response(sys_cl, T=t)

    # Calculate settling time (2% threshold of maximum deflection)
    peak = np.max(np.abs(y))
    threshold = 0.02 * peak
    outside_boundary = np.where(np.abs(y) > threshold)[0]
    actual_ts = t[outside_boundary[-1]] if len(outside_boundary) > 0 else 0

    # 3. Calculate Smoothness / Acceleration Penalty
    # We take the derivative of the output response to calculate acceleration profile
    velocity = np.diff(y) / np.diff(t)
    acceleration = np.diff(velocity) / np.diff(t[:-1])
    acceleration_penalty = np.sum(acceleration ** 2)  # Penalizes sharp, aggressive jerks

    # 4. Multi-objective Target
    # Term A: Heavily punish missing the 1.5s target
    # Term B: Punish aggressive changes to guarantee smoothness
    settling_cost = 1000 * (actual_ts - 1.5) ** 2
    smoothness_cost = 0.1 * acceleration_penalty

    return settling_cost + smoothness_cost


# Run the programmatic auto-tuner
initial_guess = [10.0, 1.0, 5.0]  # Higher initial derivative guess for damping
result = opt.minimize(objective, initial_guess, method='Nelder-Mead')

Kp_opt, Ki_opt, Kd_opt = result.x
print(f"Smooth Auto-Tuned Gains -> Kp: {Kp_opt:.4f}, Ki: {Ki_opt:.4f}, Kd: {Kd_opt:.4f}")
