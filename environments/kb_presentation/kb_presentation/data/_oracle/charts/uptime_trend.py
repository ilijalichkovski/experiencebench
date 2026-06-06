import matplotlib.pyplot as plt
months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
vals = [65.5, 67.6, 68.3, 70.1, 71.5, 72.2]
fig, ax = plt.subplots(figsize=(6,3.4))
ax.plot(months, vals, marker='o', color='#1F6F6B')
ax.set_title('Drift-6 monthly uptime trend (H1 2026)')
ax.set_ylabel('uptime %')
fig.tight_layout(); fig.savefig('out.png', dpi=120)
