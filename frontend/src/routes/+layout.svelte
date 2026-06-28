<script>
  import '../app.css';

  const nav = [
    { href: '/',           label: 'Dashboard',  icon: '🏠' },
    { href: '/chat',       label: 'Chat',        icon: '🤖' },
    { href: '/messages',   label: 'Nachrichten', icon: '💬' },
    { href: '/notes',      label: 'Notizen',     icon: '📝' },
    { href: '/calendar',   label: 'Kalender',    icon: '📅' },
    { href: '/transport',  label: 'Transport',   icon: '🚂' },
  ];
</script>

<div class="flex h-screen">
  <!-- Sidebar -->
  <aside class="w-56 bg-gray-900 border-r border-gray-800 flex flex-col">
    <div class="p-4 border-b border-gray-800">
      <h1 class="text-lg font-bold text-brand-500">Grandscherbn</h1>
      <p class="text-xs text-gray-500 mt-0.5">Philipps Life OS</p>
    </div>
    <nav class="flex-1 p-2 space-y-1">
      {#each nav as item}
        <a
          href={item.href}
          class="flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-gray-300 hover:bg-gray-800 hover:text-white transition-colors"
        >
          <span>{item.icon}</span>
          <span>{item.label}</span>
        </a>
      {/each}
    </nav>
    <div class="p-3 border-t border-gray-800 text-xs text-gray-600">
      Alles lokal · Kein Cloud
    </div>
  </aside>

  <!-- Main content -->
  <main class="flex-1 overflow-auto p-6">
    <slot />
  </main>
</div>
