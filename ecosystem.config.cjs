// http://localhost:8250 (the built site; run `npm run build` first)
module.exports = {
  apps: [
    {
      name: 'superbridge-website',
      script: 'python3',
      args: '-m http.server 8250 --directory dist',
      interpreter: 'none',
      cwd: __dirname,
    },
  ],
};
