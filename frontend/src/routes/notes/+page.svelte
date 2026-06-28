<script>
  let searchQuery = '';
  let results = [];
  let searching = false;

  async function search() {
    if (!searchQuery.trim()) return;
    searching = true;
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: `Finde in meinen Notizen: ${searchQuery}` }),
    });
    const data = await res.json();
    results = [{ answer: data.answer }];
    searching = false;
  }

  function onKey(e) {
    if (e.key === 'Enter') search();
  }
</script>

<div class="max-w-3xl">
  <h2 class="text-xl font-bold mb-2">Obsidian Vault</h2>
  <p class="text-sm text-gray-500 mb-4">Durchsuche deinen Vault mit KI-Unterstützung</p>

  <div class="flex gap-2 mb-6">
    <input
      bind:value={searchQuery}
      on:keydown={onKey}
      placeholder="Was suchst du in deinen Notizen?"
      class="flex-1 bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-brand-500"
    />
    <button
      on:click={search}
      disabled={searching}
      class="px-5 py-3 bg-brand-500 hover:bg-brand-600 disabled:opacity-50 rounded-xl text-sm font-medium"
    >
      Suchen
    </button>
  </div>

  {#if searching}
    <p class="text-gray-500 text-sm">Durchsuche Vault...</p>
  {:else if results.length > 0}
    {#each results as result}
      <div class="bg-gray-900 rounded-xl p-4 border border-gray-800">
        <pre class="whitespace-pre-wrap font-sans text-sm text-gray-200">{result.answer}</pre>
      </div>
    {/each}
  {/if}
</div>
