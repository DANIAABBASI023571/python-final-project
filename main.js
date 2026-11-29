// Hospital Management System Main Client Script

document.addEventListener('DOMContentLoaded', function() {
    // 1. Auto-dismiss Bootstrap flash alerts after 6 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            try {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            } catch (e) {}
        }, 6000);
    });

    // 2. Dynamic Appointment Slot Picker (FR-APT-001 & FR-APT-002)
    const doctorSelect = document.getElementById('doctor_select');
    const dateInput = document.getElementById('appointment_date_input');
    const slotSelect = document.getElementById('time_slot_select');
    const slotLoading = document.getElementById('slot_loading');

    function fetchAvailableSlots() {
        if (!doctorSelect || !dateInput || !slotSelect) return;

        const doctorId = doctorSelect.value;
        const dateVal = dateInput.value;

        if (!doctorId || !dateVal) {
            slotSelect.innerHTML = '<option value="">-- Please select doctor and date first --</option>';
            slotSelect.disabled = true;
            return;
        }

        if (slotLoading) slotLoading.classList.remove('d-none');
        slotSelect.disabled = true;

        fetch(`/appointments/api/available-slots?doctor_id=${doctorId}&date=${dateVal}`)
            .then(response => response.json())
            .then(data => {
                slotSelect.innerHTML = '';
                if (data.slots && data.slots.length > 0) {
                    const defaultOpt = document.createElement('option');
                    defaultOpt.value = '';
                    defaultOpt.textContent = '-- Select an Available Slot --';
                    slotSelect.appendChild(defaultOpt);

                    data.slots.forEach(slot => {
                        const opt = document.createElement('option');
                        opt.value = slot;
                        opt.textContent = slot;
                        slotSelect.appendChild(opt);
                    });
                    slotSelect.disabled = false;
                } else {
                    const opt = document.createElement('option');
                    opt.value = '';
                    opt.textContent = 'No available slots for selected date (Fully booked or off-duty)';
                    slotSelect.appendChild(opt);
                    slotSelect.disabled = true;
                }
            })
            .catch(err => {
                console.error('Error fetching slots:', err);
                slotSelect.innerHTML = '<option value="">Error loading slots</option>';
            })
            .finally(() => {
                if (slotLoading) slotLoading.classList.add('d-none');
            });
    }

    if (doctorSelect) doctorSelect.addEventListener('change', fetchAvailableSlots);
    if (dateInput) dateInput.addEventListener('change', fetchAvailableSlots);

    // 3. Dynamic Prescription Item Adder
    const addDrugBtn = document.getElementById('add_prescription_item_btn');
    const itemsTableBody = document.getElementById('prescription_items_tbody');

    if (addDrugBtn && itemsTableBody) {
        addDrugBtn.addEventListener('click', function() {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><input type="text" name="medicine_name[]" class="form-control form-control-sm" placeholder="e.g. Amoxicillin" required></td>
                <td><input type="text" name="dosage[]" class="form-control form-control-sm" placeholder="e.g. 500mg" required></td>
                <td><input type="text" name="frequency[]" class="form-control form-control-sm" placeholder="e.g. 3 times daily" required></td>
                <td><input type="text" name="duration[]" class="form-control form-control-sm" placeholder="e.g. 7 days" required></td>
                <td><input type="text" name="instructions[]" class="form-control form-control-sm" placeholder="e.g. After meals"></td>
                <td class="text-center">
                    <button type="button" class="btn btn-sm btn-outline-danger remove-item-btn"><i class="fas fa-trash"></i></button>
                </td>
            `;
            itemsTableBody.appendChild(row);
        });

        itemsTableBody.addEventListener('click', function(e) {
            if (e.target.closest('.remove-item-btn')) {
                const row = e.target.closest('tr');
                if (itemsTableBody.querySelectorAll('tr').length > 1) {
                    row.remove();
                } else {
                    alert('Prescription must contain at least one medication item.');
                }
            }
        });
    }
});
