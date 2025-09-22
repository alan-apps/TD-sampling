import streamlit as st
import math
import random
import pandas as pd
from collections import Counter, deque

# Step 1: Build Sampling Frame
def build_sampling_frame_ui():
    sampling_frame = {}
    group_stats = {}

    num_groups = st.number_input("🔢 How many device groups?", min_value=1, step=1)

    for g in range(1, num_groups + 1):
        group_name = f"group_{g}"
        sampling_frame[group_name] = []

        num_devices = st.number_input(f"📦 Devices in {group_name}", min_value=1, step=1, key=f"{group_name}_count")

        device_names = [f"{group_name}_device_{d}" for d in range(1, num_devices + 1)]
        sampling_frame[group_name] = device_names

        sample_count = max(1, math.ceil(0.05 * num_devices))
        group_stats[group_name] = {
            'total_devices': num_devices,
            'required_samples': sample_count
        }

    return sampling_frame, group_stats

# Step 2: Select Devices
def select_devices_by_group(sampling_frame, group_stats):
    selected_devices = {group: [] for group in sampling_frame}
    already_selected = set()

    for group, devices in sampling_frame.items():
        required = group_stats[group]['required_samples']
        available = [d for d in devices if d not in already_selected]
        random.shuffle(available)
        chosen = available[:required]
        selected_devices[group] = chosen
        already_selected.update(chosen)

    total_selected = sum(len(devs) for devs in selected_devices.values())
    if total_selected < 5:
        all_devices = [d for devs in sampling_frame.values() for d in devs]
        unused_devices = [d for d in all_devices if d not in already_selected]

        while total_selected < 5:
            new_device = unused_devices.pop() if unused_devices else random.choice(list(already_selected))
            group = next(g for g, devs in sampling_frame.items() if new_device in devs)
            selected_devices[group].append(new_device)
            already_selected.add(new_device)
            total_selected += 1

    return selected_devices

# Step 3: Assign Samples to Years
def assign_samples_to_years(sampling_frame, selected_devices):
    years = [f"Year_{i+1}" for i in range(5)]
    device_counts = Counter()
    device_to_group = {}

    for g, devs in selected_devices.items():
        for d in devs:
            device_counts[d] += 1
            device_to_group[d] = g

    first_full_done = {d: False for d in device_counts}
    remaining_reviews = dict(device_counts)
    year_assignments = {y: [] for y in years}
    groups = deque(sorted(selected_devices.keys()))
    total_reviews = sum(device_counts.values())
    last_device = None
    year_idx = 0

    while total_reviews > 0:
        year = years[year_idx % len(years)]
        picked = False

        for _ in range(len(groups)):
            g = groups[0]
            candidates = [d for d in selected_devices[g] if remaining_reviews.get(d, 0) > 0]
            full_candidates = [d for d in candidates if not first_full_done[d]]

            if full_candidates:
                d = full_candidates[0]
                review_type = 'full'
            elif candidates:
                non_last = [d for d in candidates if d != last_device] or candidates
                d = non_last[0]
                review_type = 'pms'
            else:
                groups.rotate(-1)
                continue

            year_assignments[year].append((g, d, review_type))
            if review_type == 'full':
                first_full_done[d] = True
            remaining_reviews[d] -= 1
            last_device = d
            total_reviews -= 1
            groups.rotate(-1)
            picked = True
            break

        if not picked:
            remaining_devices = [d for d, rem in remaining_reviews.items() if rem > 0]
            if remaining_devices:
                d = remaining_devices[0]
                g = device_to_group[d]
                review_type = 'full' if not first_full_done[d] else 'pms'
                year_assignments[year].append((g, d, review_type))
                if review_type == 'full':
                    first_full_done[d] = True
                remaining_reviews[d] -= 1
                last_device = d
                total_reviews -= 1

        year_idx += 1

    rows = []
    for g, devices in sampling_frame.items():
        for d in devices:
            row = {'device_group': g, 'device_id': d}
            for y in years:
                row[y] = ''
            rows.append(row)

    device_row_map = {r['device_id']: r for r in rows}
    for y, assignments in year_assignments.items():
        for g, d, t in assignments:
            device_row_map[d][y] = t

    df = pd.DataFrame(rows)
    return df

# Streamlit App Layout
st.set_page_config(page_title="Audit Sampling Planner", layout="wide")
st.title("📋 Audit Sampling Planner")

sampling_frame, group_stats = build_sampling_frame_ui()

if sampling_frame and group_stats:
    if st.button("Generate Sampling Grid"):
        selected_devices = select_devices_by_group(sampling_frame, group_stats)
        sampling_grid = assign_samples_to_years(sampling_frame, selected_devices)

        st.subheader("🎯 Selected Devices by Group")
        for group, devices in selected_devices.items():
            st.markdown(f"**{group}**: {', '.join(devices)}")

        st.subheader("📅 Sampling Grid")
        st.dataframe(sampling_grid)

        csv = sampling_grid.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download CSV", csv, "PMS.csv", "text/csv")