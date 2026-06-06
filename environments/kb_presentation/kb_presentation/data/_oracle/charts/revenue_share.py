import matplotlib.pyplot as plt
segs = ['Drift AMRs', 'Sable drones', 'Perception modules', 'Support & SaaS']
shares = [13.2, 32.1, 30.2, 24.5]
fig, ax = plt.subplots(figsize=(5,5))
ax.pie(shares, labels=segs, autopct='%1.1f%%', colors=['#1F6F6B', '#E8743B', '#6B8F71', '#B0823B'])
ax.set_title('Revenue share by segment (Q2 2026)')
fig.tight_layout(); fig.savefig('out.png', dpi=120)
