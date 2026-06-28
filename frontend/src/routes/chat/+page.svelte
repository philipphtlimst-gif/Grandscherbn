<script>
  let input = '';
  let messages = [];
  let loading = false;

  async function send() {
    if (!input.trim() || loading) return;
    const question = input.trim();
    input = '';
    messages = [...messages, { role: 'user', content: question }];
    loading = true;

    const assistantMsg = { role: 'assistant', content: '' };
    messages = [...messages, assistantMsg];

    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: question }),
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        assistantMsg.content += decoder.decode(value);
        messages = [...messages];
      }
    } catch (e) {
      assistantMsg.content = `Fehler: ${e.message}`;
      messages = [...messages];
    } finally {
      loading = false;
    }
  }

  function onKey(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }
</script>

<div class="flex flex-col h-full max-w-3xl">
  <h2 class="text-xl font-bold mb-4">KI-Chat</h2>

  <div class="flex-1 overflow-auto space-y-4 mb-4 min-h-0">
    {#if messages.length === 0}
      <div class="text-gray-600 text-sm">
        Stell mir eine Frage — ich kenne deinen Obsidian-Vault, deine Termine und mehr.
      </div>
    {/if}
    {#each messages as msg}
      <div class="flex {msg.role === 'user' ? 'justify-end' : 'justify-start'}">
        <div class="max-w-[80%] rounded-xl px-4 py-3 text-sm {msg.role === 'user' ? 'bg-brand-600 text-white' : 'bg-gray-800 text-gray-100'}">
          <pre class="whitespace-pre-wrap font-sans">{msg.content}{msg.role === 'assistant' && loading && msg === messages[messages.length - 1] ? '▊' : ''}</pre>
        </div>
      </div>
    {/each}
  </div>

  <div class="flex gap-2">
    <textarea
      bind:value={input}
      on:keydown={onKey}
      placeholder="Frag mich etwas... (Enter zum Senden)"
      rows="2"
      class="flex-1 bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-sm resize-none focus:outline-none focus:border-brand-500"
    ></textarea>
    <button
      on:click={send}
      disabled={loading}
      class="px-5 py-3 bg-brand-500 hover:bg-brand-600 disabled:opacity-50 rounded-xl text-sm font-medium transition-colors"
    >
      Senden
    </button>
  </div>
</div>
