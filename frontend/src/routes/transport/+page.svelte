<script>
  let origin = 'Imst';
  let destination = '';
  let results = null;
  let loading = false;
  let error = null;

  async function search() {
    if (!destination.trim()) return;
    loading = true;
    error = null;
    results = null;
    try {
      const res = await fetch('/api/transport/search?' + new URLSearchParams({
        origin, destination,
        datetime: new Date().toISOString(),
      }));
      results = await res.json();
    } catch (e) {
      error = e.message;
    } finally {
      loading = false;
    }
  }
</script>

<div class="max-w-2xl">
  <h2 class="text-xl font-bold mb-4">Transport</h2>

  <div class="bg-gray-900 rounded-xl p-4 border border-gray-800 mb-4">
    <div class="grid grid-cols-2 gap-3 mb-3">
      <div>
        <label class="text-xs text-gray-500 mb-1 block">Von</label>
        <input
          bind:value={origin}
          class="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
        />
      </div>
      <div>
        <label class="text-xs text-gray-500 mb-1 block">Nach</label>
        <input
          bind:value={destination}
          placeholder="z.B. Innsbruck"
          class="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
        />
      </div>
    </div>
    <button
      on:click={search}
      disabled={loading}
      class="w-full py-2 bg-brand-500 hover:bg-brand-600 disabled:opacity-50 rounded-lg text-sm font-medium"
    >
      ÖBB-Verbindungen suchen
    </button>
  </div>

  {#if loading}
    <p class="text-gray-500 text-sm">Suche Verbindungen...</p>
  {:else if error}
    <p class="text-red-400 text-sm">{error}</p>
  {:else if results}
    {#if results.error}
      <p class="text-amber-400 text-sm">{results.error}</p>
    {:else if results.journeys?.length > 0}
      <div class="space-y-3">
        {#each results.journeys as journey, i}
          <div class="bg-gray-900 rounded-xl p-4 border border-gray-800">
            <p class="text-xs text-gray-500 mb-2">Verbindung {i + 1}</p>
            {#each journey.legs as leg}
              <div class="flex gap-3 text-sm mb-1">
                <span class="text-brand-500 font-mono w-12 shrink-0">
                  {leg.departure ? new Date(leg.departure).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit' }) : ''}
                </span>
                <span>{leg.origin} → {leg.destination}</span>
                <span class="text-gray-500">{leg.line}</span>
              </div>
            {/each}
          </div>
        {/each}
      </div>
    {:else}
      <p class="text-gray-600 text-sm">Keine Verbindungen gefunden</p>
    {/if}
  {/if}
</div>
