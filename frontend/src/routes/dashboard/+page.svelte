<script>
  import { onMount } from 'svelte';
  import { Chart, registerables } from 'chart.js';
  import { get, post } from '#lib/api.js';
  import { formatCurrency, formatDate, formatSignedAmount, isDebitTxn } from '#lib/utils.js';

  Chart.register(...registerables);

  let balance = 0;
  let monthlyAllowance = 0;
  let dailyAllowance = 0;
  let allowanceChange = null;
  let recentTransactions = [];
  let loading = true;
  let canvas;
  let chart;
  let chartData;

  onMount(async () => {
    try {
      const data = await get('/api/dashboard');
      balance = data.balance;
      monthlyAllowance = data.monthly_allowance;
      dailyAllowance = data.daily_allowance;
      allowanceChange = data.allowance_change;
      recentTransactions = data.recent_transactions;
      chartData = data.chart_data;
    } catch (err) {
      console.error('Dashboard load failed:', err);
    } finally {
      loading = false;
    }

    return () => {
      if (chart) chart.destroy();
    };
  });

  async function dismissChange() {
    allowanceChange = null;
    try {
      await post('/api/dashboard/allowance-change/dismiss', {});
    } catch (err) {
      console.error('Dismiss failed:', err);
    }
  }

  $: if (canvas && chartData && chartData.labels && chartData.labels.length > 0) {
    if (chart) chart.destroy();

    chart = new Chart(canvas, {
      type: 'line',
      data: {
        labels: chartData.labels,
        datasets: [
          {
            label: 'Balance',
            data: chartData.balances,
            borderColor: balance >= 0 ? '#43a047' : '#e53935',
            backgroundColor: balance >= 0 ? 'rgba(67,160,71,0.1)' : 'rgba(229,57,53,0.1)',
            fill: true,
            tension: 0.3
          }
        ]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { display: false }
        },
        scales: {
          y: {
            ticks: {
              callback: (v) => '$' + v.toFixed(2)
            }
          }
        }
      }
    });
  }
</script>

<h2>Dashboard</h2>

{#if loading}
  <p aria-busy="true">Loading dashboard...</p>
{:else}
  {#if allowanceChange}
    <article class="allowance-notice">
      <p>
        {#if allowanceChange.new_amount <= 0}
          Your allowance has been paused (it was {formatCurrency(allowanceChange.old_amount)}/month).
        {:else if allowanceChange.old_amount <= 0}
          Your allowance is now <strong>{formatCurrency(allowanceChange.new_amount)}</strong>/month.
        {:else}
          Your allowance {allowanceChange.new_amount > allowanceChange.old_amount ? 'went up' : 'went down'}
          from {formatCurrency(allowanceChange.old_amount)} to
          <strong>{formatCurrency(allowanceChange.new_amount)}</strong>/month.
        {/if}
        <small>Changed {formatDate(allowanceChange.changed_at)}</small>
      </p>
      <button class="secondary outline" on:click={dismissChange}>Got it</button>
    </article>
  {/if}

  <div class="grid">
    <article class="text-center">
      <header>Current Balance</header>
      <p class="balance-display {balance >= 0 ? 'balance-positive' : 'balance-negative'}">
        {formatCurrency(balance)}
      </p>
    </article>
    <article class="text-center">
      <header>Monthly Allowance</header>
      {#if monthlyAllowance > 0}
        <p class="balance-display">{formatCurrency(monthlyAllowance)}</p>
        <small>{formatCurrency(dailyAllowance)} per day this month</small>
      {:else}
        <p class="balance-display">Paused</p>
      {/if}
    </article>
  </div>

  <article>
    <header>Balance History (Last 90 Days)</header>
    {#if recentTransactions.length === 0}
      <p>No transactions yet. Your daily allowance will appear here.</p>
    {:else}
      <canvas bind:this={canvas}></canvas>
    {/if}
  </article>

  <article>
    <header>Recent Transactions</header>
    {#if recentTransactions.length === 0}
      <p>No transactions yet.</p>
    {:else}
      <figure>
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Type</th>
              <th>Amount</th>
              <th>Description</th>
              <th>Balance</th>
            </tr>
          </thead>
          <tbody>
            {#each recentTransactions as txn}
              <tr>
                <td>{formatDate(txn.created_at)}</td>
                <td><span class="badge badge-{txn.type}">{txn.type}</span></td>
                <td class={isDebitTxn(txn) ? 'balance-negative' : 'balance-positive'}>
                  {formatSignedAmount(txn)}
                </td>
                <td>{txn.description}</td>
                <td class={txn.balance_after >= 0 ? 'balance-positive' : 'balance-negative'}>
                  {formatCurrency(txn.balance_after)}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </figure>
    {/if}
  </article>
{/if}
