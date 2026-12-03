(() => {
  'use strict';
  const PP = (window.PP = {});

  PP.ALGS = [
    { id: 'quintic', label: 'Quintic', short: 'Q', cssVar: '--alg-quintic', scrVar: '--scr-alg-quintic' },
    { id: 'qp', label: 'QP (MLP)', short: 'QP', cssVar: '--alg-qp', scrVar: '--scr-alg-qp' },
  ];
  PP.FN = ['NONE', 'LCC', 'LKA', 'ELK'];
  PP.FN_VAR = ['--fn-none', '--fn-lcc', '--fn-lka', '--fn-elk'];

  PP.clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  PP.lerp = (a, b, u) => a + (b - a) * u;

  PP.f = (x, nd = 1) => {
    if (x == null || !isFinite(x)) return '—';
    if (Math.abs(x) < 0.5 * Math.pow(10, -nd)) x = 0;
    return (document.documentElement.lang === 'en' ? x.toFixed(nd) : x.toFixed(nd).replace('.', ',')).replace('-', '−');
  };
  PP.fs = (x, nd = 0) => {
    const s = PP.f(x, nd);
    return x != null && isFinite(x) && x > 0 && s !== '0' && s !== '0,0' ? '+' + s : s;
  };
  PP.vn = (s) => document.documentElement.lang === 'en' ? String(s).replace(/(\d),(\d)/g, '$1.$2') : String(s).replace(/(\d)\.(\d)/g, '$1,$2');
  PP.limit = (s) => PP.vn(String(s).replace('<=', '≤').replace('>=', '≥'));
})();
