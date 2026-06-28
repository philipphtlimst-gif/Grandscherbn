<script>
  import { onMount } from 'svelte';

  let messages = [];
  let total = 0;
  let loading = true;
  let selectedSource = '';
  let drafting = null;
  let draftText = '';

  const sources = ['', 'email', 'telegram', 'signal', 'whatsapp'];
  const sourceLabels = { '': 'Alle', email: 'E-Mail', telegram: 'Telegram', signal: 'Signal', whatsapp: 'WhatsApp' };

  async function load() {
    loading = true;
    const params = new URLSearchParams({ limit: '50' });
    if (selectedSource) params.set('source', selectedSource);
    const res = await fetch(`/api/messages?${params}`);
    const data = await res.json();
    messages = data.messages;
    total = data.total;
    loading = false;
  }

  onMount(load);

  async function createDraft(msgId) {
    drafting = msgId;
    const res = await fetch(`/api/messages/${msgId}/draft`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tone: 'freundlich' }),
    });
    const data = await res.json();
    draftText = data.body;
  }

  async function sendDraft(draftId) {
    await fetch(`/api/drafts/${draftId}/send`, { method: 'POST' });
    drafting = null;
    draftText = '';
    await load();
  }

  function timeAgo(iso) {
    const d = new Date(iso);
    return d.toLocaleString('de-AT', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  }
</script>

<div class="max-w-3xl">
  <h2 class="text-xl font-bold mb-4">Unified Inbox</h2>

  <div class="flex gap-2 mb-4">
    {#each sources as src}
      <button
        on:click={() => { selectedSource = src; load(); }}
        class="px-3 py-1 rounded-full text-xs {selectedSource === src ? 'bg-brand-500 text-white' : 'bg-gray-800 text-gray-400 hover:bg-gray-700'}"
      >
        {sourceLabels[src]}
      </button>
    {/each}
  </div>

  {#if loading}
    <p class="text-gray-500 text-sm">Lade Nachrichten...</p>
  {:else if messages.length === 0}
    <p class="text-gray-600 text-sm">Keine Nachrichten</p>
  {:else}
    <div class="space-y-2">
      {#each messages as msg}
        <div class="bg-gray-900 rounded-xl p-4 border border-gray-800 {!msg.is_read ? 'border-brand-500/30' : ''}">
          <div class="flex items-start justify-between gap-4">
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 mb-1">
                <span class="text-xs text-gray-500 uppercase">{msg.source}</span>
                <span class="text-sm font-medium">{msg.sender}</span>
                <span class="text-xs text-gray-600">{timeAgo(msg.timestamp)}</span>
                {#if !msg.is_read}
                  <span class="w-2 h-2 rounded-full bg-brand-500 shrink-0"></span>
                {/if}
              </div>
              <p class="text-sm text-gray-300 line-clamp-3">{msg.body}</p>
            </div>
            <button
              on:click={() => createDraft(msg.id)}
              class="shrink-0 text-xs px-3 py-1.5 bg-gray-800 hover:bg-brand-500 rounded-lg transition-colors"
            >
              Antworten lassen
            </button>
          </div>

          {#if drafting === msg.id}
            <div class="mt-3 border-t border-gray-800 pt-3">
              <p class="text-xs text-gray-500 mb-2">KI-Entwurf (bearbeite vor dem Senden):</p>
              <textarea
                bind:value={draftText}
                rows="3"
                class="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm resize-none focus:outline-none focus:border-brand-500"
              ></textarea>
              <div class="flex gap-2 mt-2">
                <button class="px-3 py-1.5 bg-brand-500 hover:bg-brand-600 rounded-lg text-xs">
                  Senden
                </button>
                <button
                  on:click={() => { drafting = null; draftText = ''; }}
                  class="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 rounded-lg text-xs"
                >
                  Verwerfen
                </button>
              </div>
            </div>
          {/if}
        </div>
      {/each}
    </div>
  {/if}
</div>
