// Runs in the hotel's page during a check only. Passes on the price reply the page itself asked for; sends nothing.
(() => {
  const WANTED = [/\/\/apis\.ihg\.com\/availability\/v3\/hotels\/offers/, /\/shop\/service\/rooms\/roomrates\//, /\/mi\/query\/PhoenixBookDTTSearchProductsByProperty/];
  const wanted = (u) => WANTED.some((rx) => rx.test(u));
  const pass = (url, text) => window.postMessage({jhpReader: 1, url, text}, location.origin);
  const realFetch = window.fetch;
  window.fetch = function (...args) {
    const reply = realFetch.apply(this, args);
    const url = new URL(args[0]?.url ?? args[0], location.href).href;
    if (wanted(url)) reply.then((r) => r.clone().text()).then((t) => pass(url, t)).catch(() => {});
    return reply;
  };
  const realOpen = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (method, u, ...rest) {
    const url = new URL(u, location.href).href;
    if (wanted(url)) this.addEventListener('load', () => {
      const plain = this.responseType === '' || this.responseType === 'text';
      if (plain || this.responseType === 'json') pass(url, plain ? this.responseText : JSON.stringify(this.response));
    });
    return realOpen.call(this, method, u, ...rest);
  };
})();
