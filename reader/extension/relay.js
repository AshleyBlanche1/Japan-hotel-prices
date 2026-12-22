window.addEventListener('message', (e) => {
  if (e.source === window && e.data?.jhpReader === 1) chrome.runtime.sendMessage({jhpReader: 1, url: e.data.url, text: e.data.text}).catch(() => {});
});
