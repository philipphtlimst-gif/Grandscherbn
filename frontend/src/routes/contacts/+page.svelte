<script>
  import { onMount } from 'svelte';

  let contacts = [];
  let loading = true;
  let filter = 'all'; // all | stale

  onMount(load);

  async function load() {
    loading = true;
    const url = filter === 'stale' ? '/api/contacts/stale' : '/api/contacts';
    const res = await fetch(url);
    contacts = await res.json();
    loading = false;
  }

  function daysColor(days) {
    if (days === null) return 'text-gray-600';
    if (days > 30) return 'text-red-400';
    if (days > 21) return 'text-amber-400';
    if (days > 7) return 'text-yellow-400';
    return 'text-green-400';
  }

  function daysLabel(days) {
    if (days === null) return 'Noch nie';
    if (days === 0) return 'Heute';
    if (days === 1) return 'Gestern';
    return `vor ${days} Tagen`;
  }
</script>

<div class="max-w-3xl">
  <div class="flex items-center justify-between mb-6">
    <h2 class="text-xl font-bold">Kontakt-Gedächtnis</h2>
    <div class="flex gap-2">
      <button
        on:click={() => { filter = 'all'; load(); }}
        class="px-3 py-1 rounded-full text-xs {filter === 'all' ? 'bg-brand-500 text-white' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}"
      >
        Alle
      </button>
      <button
        on:click={() => { filter = 'stale'; load(); }}
        class="px-3 py-1 rounded-full text-xs {filter === 'stale' ? 'bg-amber-500 text-white' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}"
      >
        Lange nicht kontaktiert
      </button>
    </div>
  </div>

  {#if loading}
    <p class="text-gray-500 text-sm">Lade Kontakte...</p>
  {:else if contacts.length === 0}
    <div class="text-center py-12 text-gray-600">
      <p class="text-lg mb-2">Noch keine Kontakte</p>
      <p class="text-sm">Kontakte werden automatisch aus deinen Nachrichten gespeichert.</p>
    </div>
  {:else}
    <div class="space-y-2">
      {#each contacts as contact}
        <div class="bg-gray-900 rounded-xl p-4 border {contact.stale ? 'border-amber-800/50' : 'border-gray-800'} flex items-center gap-4">
          <div class="w-10 h-10 rounded-full bg-gray-700 flex items-center justify-center text-lg shrink-0">
            {contact.name.charAt(0).toUpperCase()}
          </div>
          <div class="flex-1 min-w-0">
            <p class="font-medium">{contact.name}</p>
            <p class="text-xs text-gray-500 truncate">{contact.identifier}</p>
            {#if contact.topics.length > 0}
              <div class="flex gap-1 mt-1 flex-wrap">
                {#each contact.topics.slice(0, 3) as topic}
                  <span class="text-xs bg-gray-800 px-2 py-0.5 rounded-full text-gray-400">{topic}</span>
                {/each}
              </div>
            {/if}
          </div>
          <div class="text-right shrink-0">
            <p class="text-sm {daysColor(contact.days_since)}">{daysLabel(contact.days_since)}</p>
            {#if contact.stale}
              <p class="text-xs text-amber-500 mt-0.5">Meld dich mal!</p>
            {/if}
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>
