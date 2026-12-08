<script>
  import { onMount } from 'svelte';
  import { get, put } from '#lib/api.js';

  let savingsPercent = '';
  let creditPercent = '';
  let loading = true;
  let saving = false;
  let error = '';
  let saved = false;

  // The API stores rates as fractions (0.05); the form shows percents (5).
  const toPercent = (rate) => +(rate * 100).toFixed(4);

  function apply(settings) {
    savingsPercent = toPercent(settings.savings_interest_rate);
    creditPercent = toPercent(settings.credit_interest_rate);
  }

  onMount(async () => {
    try {
      apply(await get('/api/admin/settings'));
    } catch (err) {
      error = err.message || 'Failed to load settings';
    } finally {
      loading = false;
    }
  });

  async function save(e) {
    e.preventDefault();
    error = '';
    saved = false;
    const savings = parseFloat(savingsPercent);
    const credit = parseFloat(creditPercent);
    if ([savings, credit].some((v) => Number.isNaN(v) || v < 0 || v > 100)) {
      error = 'Rates must be between 0% and 100%.';
      return;
    }
    saving = true;
    try {
      apply(
        await put('/api/admin/settings', {
          savings_interest_rate: savings / 100,
          credit_interest_rate: credit / 100
        })
      );
      saved = true;
    } catch (err) {
      error = err.message || 'Failed to save settings';
    } finally {
      saving = false;
    }
  }
</script>

<h2>Settings</h2>

{#if loading}
  <p aria-busy="true">Loading settings...</p>
{:else}
  <article>
    <header>Interest Rates</header>
    <form onsubmit={save}>
      <div class="grid">
        <label>
          Savings interest (% per year, APY)
          <input
            type="number"
            step="0.01"
            min="0"
            max="100"
            inputmode="decimal"
            bind:value={savingsPercent}
            required
          />
          <small>Paid at month-end on positive balances.</small>
        </label>
        <label>
          Debt penalty (% per year, APR)
          <input
            type="number"
            step="0.01"
            min="0"
            max="100"
            inputmode="decimal"
            bind:value={creditPercent}
            required
          />
          <small>Charged at month-end on negative balances.</small>
        </label>
      </div>
      <p><small>Changes apply from the next month-end; months already settled keep the old rate. Set a rate to 0 to turn it off.</small></p>
      {#if error}
        <p style="color: red;">{error}</p>
      {/if}
      {#if saved}
        <p class="balance-positive">Settings saved.</p>
      {/if}
      <button type="submit" aria-busy={saving} disabled={saving}>Save</button>
    </form>
  </article>
{/if}
