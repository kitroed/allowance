<script>
  import { onMount } from 'svelte';
  import { get, post, put } from '#lib/api.js';
  import { formatCurrency } from '#lib/utils.js';

  let children = [];
  let loading = true;

  // Add child form
  let showAddForm = false;
  let newUsername = '';
  let newPassword = '';
  let newDisplayName = '';
  let newAllowance = '';
  let newStartingBalance = '';
  let newStartDate = '';
  let addError = '';
  let addSubmitting = false;

  // Edit child
  let editingId = null;
  let editDisplayName = '';
  let editAllowance = '';
  let editStartingBalance = '';
  let editStartDate = '';
  let editPassword = '';
  let editError = '';
  let editSubmitting = false;

  // Adjust balance
  let adjustingId = null;
  let adjustmentAmount = '';
  let adjustmentDescription = '';
  let adjustmentError = '';
  let adjustmentSubmitting = false;

  async function loadChildren() {
    try {
      children = await get('/api/admin/users');
    } catch (err) {
      console.error('Failed to load children:', err);
    } finally {
      loading = false;
    }
  }

  async function addChild(e) {
    e.preventDefault();
    addError = '';
    addSubmitting = true;
    try {
      await post('/api/admin/users', {
        username: newUsername,
        password: newPassword,
        display_name: newDisplayName,
        monthly_allowance: parseFloat(newAllowance) || 0,
        starting_balance: parseFloat(newStartingBalance) || 0,
        allowance_start_date: newStartDate || null
      });
      newUsername = '';
      newPassword = '';
      newDisplayName = '';
      newAllowance = '';
      newStartingBalance = '';
      newStartDate = '';
      showAddForm = false;
      loadChildren();
    } catch (err) {
      addError = err.message || 'Failed to add child';
    } finally {
      addSubmitting = false;
    }
  }

  function startEdit(child) {
    editingId = child.id;
    editDisplayName = child.display_name;
    editAllowance = child.monthly_allowance;
    editStartingBalance = child.starting_balance;
    editStartDate = child.allowance_start_date || '';
    editPassword = '';
    editError = '';
  }

  function cancelEdit() {
    editingId = null;
  }

  async function saveEdit(e) {
    e.preventDefault();
    editError = '';
    editSubmitting = true;
    try {
      const body = {
        display_name: editDisplayName,
        monthly_allowance: parseFloat(editAllowance) || 0,
        starting_balance: parseFloat(editStartingBalance) || 0,
        allowance_start_date: editStartDate || null
      };
      if (editPassword) body.password = editPassword;
      await put(`/api/admin/users/${editingId}`, body);
      editingId = null;
      loadChildren();
    } catch (err) {
      editError = err.message || 'Failed to update';
    } finally {
      editSubmitting = false;
    }
  }

  function startAdjust(child) {
    adjustingId = child.id;
    adjustmentAmount = '';
    adjustmentDescription = '';
    adjustmentError = '';
    if (editingId) cancelEdit();
  }

  function cancelAdjust() {
    adjustingId = null;
  }

  async function saveAdjust(e) {
    e.preventDefault();
    adjustmentError = '';
    adjustmentSubmitting = true;
    try {
      await post(`/api/admin/users/${adjustingId}/adjust`, {
        amount: parseFloat(adjustmentAmount),
        description: adjustmentDescription
      });
      adjustingId = null;
      loadChildren();
    } catch (err) {
      adjustmentError = err.message || 'Failed to adjust balance';
    } finally {
      adjustmentSubmitting = false;
    }
  }

  onMount(loadChildren);
</script>

<h2>Manage Children</h2>

<button onclick={() => (showAddForm = !showAddForm)} style="margin-bottom: 1rem;">
  {showAddForm ? 'Cancel' : 'Add Child'}
</button>

{#if showAddForm}
  <article>
    <header>Add New Child</header>
    <form onsubmit={addChild}>
      <div class="grid">
        <label>
          Display Name
          <input type="text" bind:value={newDisplayName} required />
        </label>
        <label>
          Username
          <input type="text" bind:value={newUsername} required />
        </label>
      </div>
      <div class="grid">
        <label>
          Password
          <input type="password" bind:value={newPassword} required />
        </label>
        <label>
          Monthly Allowance ($)
          <input type="number" step="0.01" min="0" bind:value={newAllowance} required />
        </label>
      </div>
      <div class="grid">
        <label>
          Starting Balance ($)
          <input type="number" step="0.01" bind:value={newStartingBalance} placeholder="0.00" />
        </label>
        <label>
          Allowance Start Date
          <input type="date" bind:value={newStartDate} />
        </label>
      </div>
      {#if addError}
        <p style="color: red;">{addError}</p>
      {/if}
      <button type="submit" aria-busy={addSubmitting} disabled={addSubmitting}>
        {addSubmitting ? 'Creating...' : 'Create Account'}
      </button>
    </form>
  </article>
{/if}

{#if loading}
  <p aria-busy="true">Loading children...</p>
{:else if children.length === 0}
  <p>No children added yet. Click "Add Child" to create an account.</p>
{:else}
  <figure>
    <table class="responsive-table">
      <thead>
        <tr>
          <th>Name</th>
          <th>Username</th>
          <th>Monthly Allowance</th>
          <th>Balance</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        {#each children as child}
          {#if editingId === child.id}
            <tr>
              <td colspan="5" class="cell-full">
                <form onsubmit={saveEdit} style="margin: 0;">
                  <div class="grid">
                    <label>
                      Name
                      <input type="text" bind:value={editDisplayName} required />
                    </label>
                    <label>
                      Monthly Allowance ($)
                      <input type="number" step="0.01" min="0" bind:value={editAllowance} required />
                    </label>
                  </div>
                  <div class="grid">
                    <label>
                      Starting Balance ($)
                      <input type="number" step="0.01" bind:value={editStartingBalance} />
                    </label>
                    <label>
                      Start Date
                      <input type="date" bind:value={editStartDate} />
                    </label>
                    <label>
                      New Password (optional)
                      <input type="password" bind:value={editPassword} placeholder="Leave blank to keep" />
                    </label>
                  </div>
                  {#if editError}
                    <p style="color: red;">{editError}</p>
                  {/if}
                  <div class="button-group">
                    <button type="submit" aria-busy={editSubmitting} disabled={editSubmitting}>Save</button>
                    <button type="button" class="outline" onclick={cancelEdit}>Cancel</button>
                  </div>
                </form>
              </td>
            </tr>
          {:else if adjustingId === child.id}
            <tr>
              <td colspan="5" class="cell-full">
                <form onsubmit={saveAdjust} style="margin: 0;">
                  <strong>Adjust Balance for {child.display_name}</strong>
                  <div class="grid">
                    <label>
                      Amount ($) (negative to deduct)
                      <input type="number" step="0.01" inputmode="decimal" bind:value={adjustmentAmount} required />
                    </label>
                    <label>
                      Description
                      <input type="text" bind:value={adjustmentDescription} placeholder="Reason..." required />
                    </label>
                  </div>
                  {#if adjustmentError}
                    <p style="color: red;">{adjustmentError}</p>
                  {/if}
                  <div class="button-group">
                    <button type="submit" aria-busy={adjustmentSubmitting} disabled={adjustmentSubmitting}>Apply</button>
                    <button type="button" class="outline" onclick={cancelAdjust}>Cancel</button>
                  </div>
                </form>
              </td>
            </tr>
          {:else}
            <tr>
              <td data-label="Name">{child.display_name}</td>
              <td data-label="Username">{child.username}</td>
              <td data-label="Monthly Allowance">{formatCurrency(child.monthly_allowance)}</td>
              <td data-label="Balance" class={child.balance >= 0 ? 'balance-positive' : 'balance-negative'}>
                {formatCurrency(child.balance)}
              </td>
              <td class="cell-full">
                <div class="button-group">
                  <a href={`/admin/children/${child.id}`} role="button" class="outline">View</a>
                  <button class="outline" onclick={() => startEdit(child)}>Edit</button>
                  <button class="outline" onclick={() => startAdjust(child)}>Adjust</button>
                </div>
              </td>
            </tr>
          {/if}
        {/each}
      </tbody>
    </table>
  </figure>
{/if}
