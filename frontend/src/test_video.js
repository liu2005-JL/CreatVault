const http = require('http');
http.get('http://localhost:5173/api/v1/resources/download/4PLrKNLn4Br9brTUyVjvExaXY06t_Mv4uf1Hq_nV26g', (res) => {
  const chunks = [];
  res.on('data', (c) => chunks.push(c));
  res.on('end', () => {
    const buf = Buffer.concat(chunks);
    console.log('OK', res.statusCode, res.headers['content-type'], buf.length, buf.subarray(4,8).toString());
    process.exit(0);
  });
}).on('error', (e) => { console.log('ERR', e.message); process.exit(1); });
setTimeout(() => { console.log('TIMEOUT'); process.exit(1); }, 10000);
