/* Lettura del display e del menu installati: nessuna configurazione modificata. */
const fs = require('fs'), path = require('path');
const { Client } = require(process.env.ADL_SSH2_MODULE || path.resolve(__dirname, '../target/site-capture-runtime/node_modules/ssh2'));
let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', data => input += data);
process.stdin.on('end', async () => {
  const options = JSON.parse(input);
  const host = options.host;
  const known = fs.readFileSync(path.join(process.env.USERPROFILE || process.env.HOME, '.ssh/known_hosts'), 'utf8')
    .split(/\r?\n/).filter(line => line.split(/\s+/)[0].split(',').includes(host)).map(line => line.split(/\s+/)[2]);
  if (!known.length) throw Error('Host SSH non presente in known_hosts: verificare prima la chiave della stampante.');
  const client = new Client();
  try {
    await new Promise((resolve, reject) => {
      client.once('ready', resolve).once('error', reject);
      client.connect({host, username:'root', password:options.password, readyTimeout:7000,
        hostVerifier:key => known.includes(key.toString('base64'))});
    });
    const read = command => new Promise((resolve, reject) => client.exec(command, (error, stream) => {
      if(error) return reject(error);
      const chunks=[]; let size=0, errors='';
      stream.on('data', data => {size+=data.length;if(size>8000000){stream.close();reject(Error('Risposta troppo grande'));}else chunks.push(data);});
      stream.stderr.on('data', data => errors+=data);
      stream.on('close', code => code ? reject(Error(errors || 'Lettura SSH non riuscita')) : resolve(Buffer.concat(chunks)));
    }));
    let result;
    if(options.adapter==='k1c-display') {
      const metadata=(await read('cat /usr/data/powerscreen/release_info.json; sha256sum /usr/data/powerscreen/powerscreen; cat /sys/class/graphics/fb0/virtual_size; cat /sys/class/graphics/fb0/bits_per_pixel; cat /sys/class/graphics/fb0/stride; cat /sys/class/graphics/fb0/pan')).toString().trim().split('\n');
      if(metadata.length!==6) throw Error('Metadati del display incompleti');
      const [width, virtualHeight]=metadata[2].split(',').map(Number), bpp=Number(metadata[3]), stride=Number(metadata[4]);
      const [x,y]=metadata[5].split(',').map(Number), height=800;
      if(width!==480 || bpp!==32 || stride!==1920 || x!==0 || !Number.isInteger(y) || y<0 || y+height>virtualHeight) throw Error('Geometria del display non supportata');
      const pixels=await read(`dd if=/dev/fb0 bs=${stride} skip=${y} count=${height} 2>/dev/null`);
      if(pixels.length!==stride*height) throw Error('Lettura del framebuffer incompleta');
      result={release:JSON.parse(metadata[0]),binary_sha256:metadata[1].split(' ')[0],width,height,stride,pixels:pixels.toString('base64')};
    } else if(options.adapter==='k1c-script') {
      const state=(await read('git -C /usr/data/helper-script rev-parse HEAD; git -C /usr/data/helper-script status --porcelain --untracked-files=no')).toString().trim().split('\n');
      if(state.length!==1 || !/^[0-9a-f]{40}$/.test(state[0])) throw Error('I sorgenti installati di ADL Script contengono modifiche locali');
      // Carica soltanto funzioni di presentazione: non avvia helper.sh, migrazioni o installazioni.
      const command='HELPER_SCRIPT_FOLDER=/usr/data/helper-script; . "$HELPER_SCRIPT_FOLDER/scripts/paths.sh"; set_paths; . "$HELPER_SCRIPT_FOLDER/scripts/menu/functions.sh"; eval "$(sed -n \'/^function get_script_version()/,/^function main_menu()/{ /^function main_menu()/q; p; }\' "$HELPER_SCRIPT_FOLDER/scripts/menu/main_menu.sh")"; main_menu_ui';
      result={source_commit:state[0],output:(await read(command)).toString()};
    } else throw Error('Procedura dispositivo sconosciuta');
    process.stdout.write(JSON.stringify(result));
  } finally {client.end();}
});
