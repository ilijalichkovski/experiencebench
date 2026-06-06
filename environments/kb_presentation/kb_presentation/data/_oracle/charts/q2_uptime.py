import matplotlib.pyplot as plt
models = ['Drift-4', 'Drift-6', 'Sable-X2']
vals = [71.7, 64.8, 64.1]
fig, ax = plt.subplots(figsize=(6,3.4))
ax.bar(models, vals, color=['#1F6F6B', '#E8743B', '#6B8F71'])
ax.set_title('Fleet mean uptime by model (Q2 2026)')
ax.set_ylabel('mean uptime %')
for i,v in enumerate(vals): ax.text(i, v+0.6, str(v), ha='center')
fig.tight_layout(); fig.savefig('out.png', dpi=120)
