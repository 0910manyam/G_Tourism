// Main JavaScript for SplitWise Clone
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Format currency inputs
    const currencyInputs = document.querySelectorAll('input[type="number"][step="0.01"]');
    currencyInputs.forEach(input => {
        input.addEventListener('blur', function() {
            if (this.value) {
                this.value = parseFloat(this.value).toFixed(2);
            }
        });
    });

    // Handle expense amount splitting
    const amountInput = document.getElementById('amount');
    if (amountInput) {
        amountInput.addEventListener('input', updateSplitAmounts);
    }

    function updateSplitAmounts() {
        const amount = parseFloat(amountInput.value) || 0;
        const checkboxes = document.querySelectorAll('.user-checkbox:checked');
        const exactAmounts = document.getElementById('exact_amounts').checked;
        
        if (!exactAmounts) {
            const shareCount = checkboxes.length + 1; // +1 for the current user
            const share = amount / shareCount;
            
            // Update the display for each checked user
            checkboxes.forEach(checkbox => {
                const amountInput = checkbox.closest('.form-check').querySelector('.amount-input');
                if (amountInput) {
                    amountInput.value = share.toFixed(2);
                }
            });
        }
    }

    // Handle split type change
    const splitTypeRadios = document.querySelectorAll('input[name="split_type"]');
    splitTypeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            if (this.value === 'equal') {
                updateSplitAmounts();
            }
        });
    });

    // Handle user checkbox changes
    const userCheckboxes = document.querySelectorAll('.user-checkbox');
    userCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            if (document.getElementById('equal_split').checked) {
                updateSplitAmounts();
            }
        });
    });

    // Initialize any date pickers
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(input => {
        if (!input.value) {
            const today = new Date().toISOString().split('T')[0];
            input.value = today;
        }
    });

    // Add animation to new expense items
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            mutation.addedNodes.forEach(function(node) {
                if (node.nodeType === 1) { // Check if it's an element node
                    if (node.classList && node.classList.contains('expense-item')) {
                        node.classList.add('animate-fade-in');
                    }
                }
            });
        });
    });

    // Start observing the expense list for changes
    const expenseList = document.querySelector('.list-group');
    if (expenseList) {
        observer.observe(expenseList, { childList: true });
    }

    // Handle form validation
    const forms = document.querySelectorAll('.needs-validation');
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', event => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
});

// Format currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(amount);
}

// Calculate and update balances
function updateBalances() {
    fetch('/api/balances')
        .then(response => response.json())
        .then(balances => {
            const balancesContainer = document.getElementById('balances-container');
            if (balancesContainer) {
                let html = '';
                
                if (Object.keys(balances).length === 0) {
                    html = '<p class="text-muted text-center my-4">No balances to show</p>';
                } else {
                    html = '<ul class="list-group">';
                    for (const [username, amount] of Object.entries(balances)) {
                        const isPositive = amount > 0;
                        html += `
                            <li class="list-group-item d-flex justify-content-between align-items-center">
                                ${username}
                                <span class="badge ${isPositive ? 'bg-success' : 'bg-danger'} rounded-pill">
                                    ${isPositive ? 'owes you' : 'you owe'} ${formatCurrency(Math.abs(amount))}
                                </span>
                            </li>
                        `;
                    }
                    html += '</ul>';
                }
                
                balancesContainer.innerHTML = html;
            }
        })
        .catch(error => console.error('Error fetching balances:', error));
}

// Call updateBalances when the page loads and after form submissions
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', updateBalances);
} else {
    updateBalances();
}
