// GERAK-01 — Intelligent Command Router (sumber SDK n8n)
// Kontrak permintaan: POST /webhook/tuah/gerak-01
//   headers: x-tuah-token: <token daripada TUAH_Gerak_Konfigurasi>
//   body:    { "command": "...", "params": {}, "request_id": "...", "source": "hermes" }
// Kontrak jawapan: { ok, kod, status, command, request_id, workflow, masa_myt, mesej, hasil }
import { workflow, node, trigger, switchCase, expr } from '@n8n/workflow-sdk';

const terimaArahan = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Terima Arahan',
    parameters: {
      httpMethod: 'POST',
      path: 'tuah/gerak-01',
      authentication: 'none',
      responseMode: 'responseNode',
      options: {}
    }
  }
});

const ambilKonfigurasi = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Ambil Konfigurasi',
    parameters: {
      resource: 'row',
      operation: 'get',
      dataTableId: { __rl: true, mode: 'name', value: 'TUAH_Gerak_Konfigurasi' },
      returnAll: true
    }
  }
});

const benteng = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Benteng - Sahkan & Fahami',
    parameters: {
      mode: 'runOnceForAllItems',
      language: 'javaScript',
      jsCode: `
const masuk = $('Terima Arahan').first().json;
const headers = masuk.headers || {};
const badan = masuk.body || {};

const konfig = {};
for (const item of $input.all()) {
  const j = item.json || {};
  if (j.kunci) { konfig[String(j.kunci)] = j.nilai; }
}

const tokenSah = String(konfig.webhook_token || '').trim();
const versiKontrak = String(konfig.versi_gerak || '0');
const tokenDiberi = String(headers['x-tuah-token'] || '').trim();
const arahan = String(badan.command || '').trim();
const reqId = String(badan.request_id || '').trim() || ('tuah-' + Date.now());
const sumber = String(badan.source || 'hermes');

const SENARAI = {
  'gerak.ping': { status: 'aktif', keterangan: 'Denyutan hidup dan pengesahan token.' },
  'gerak.senarai_arahan': { status: 'aktif', keterangan: 'Senarai arahan yang didaftarkan dalam GERAK-01.' },
  'amanah.cipta': { status: 'belum', keterangan: 'GERAK-04 (Amanah dan peringatan) belum dilaksanakan.' },
  'taklimat.harian': { status: 'belum', keterangan: 'GERAK-03 (Taklimat Wawasan) belum dilaksanakan.' },
  'notifikasi.hantar': { status: 'belum', keterangan: 'GERAK-02 (Telegram) menunggu kredensial Telegram.' },
  'audit.senarai': { status: 'belum', keterangan: 'GERAK-10 (audit) belum dilaksanakan sepenuhnya.' }
};

const masaMyt = new Intl.DateTimeFormat('ms-MY', {
  timeZone: 'Asia/Kuala_Lumpur',
  dateStyle: 'medium',
  timeStyle: 'long'
}).format(new Date());

let kod = 200;
let status = 'ok';
let mesej = 'Amanah telah disempurnakan.';
let hasil = null;

if (tokenSah.length === 0) {
  kod = 503;
  status = 'belum_dikonfigurasi';
  mesej = 'Token webhook belum disimpan dalam TUAH_Gerak_Konfigurasi (kunci: webhook_token).';
} else if (tokenDiberi.length === 0) {
  kod = 401;
  status = 'tidak_sah';
  mesej = 'Header x-tuah-token tiada. Permintaan ditolak oleh Benteng.';
} else if (tokenDiberi !== tokenSah) {
  kod = 401;
  status = 'tidak_sah';
  mesej = 'Token tidak sepadan. Permintaan ditolak oleh Benteng.';
} else if (arahan.length === 0) {
  kod = 400;
  status = 'arahan_kosong';
  mesej = 'Medan command diperlukan dalam badan permintaan.';
} else if (!SENARAI[arahan]) {
  kod = 404;
  status = 'arahan_tidak_dikenali';
  mesej = 'Arahan tidak didaftarkan dalam GERAK-01.';
} else if (SENARAI[arahan].status !== 'aktif') {
  kod = 501;
  status = 'belum_dilaksanakan';
  mesej = SENARAI[arahan].keterangan;
} else if (arahan === 'gerak.ping') {
  hasil = {
    teras: 'n8n',
    workflow: 'GERAK-01',
    versi_kontrak: versiKontrak,
    autentikasi: 'sah',
    masa_myt: masaMyt
  };
} else {
  const daftar = [];
  for (const k of Object.keys(SENARAI)) {
    daftar.push({ command: k, status: SENARAI[k].status, keterangan: SENARAI[k].keterangan });
  }
  hasil = { jumlah: daftar.length, arahan: daftar };
}

const logId = 'gerak01-' + Date.now() + '-' + Math.random().toString(36).slice(2, 8);

return [{
  json: {
    ok: kod === 200,
    kod: kod,
    status: status,
    command: arahan,
    request_id: reqId,
    workflow: 'GERAK-01',
    masa_myt: masaMyt,
    mesej: mesej,
    hasil: hasil,
    log_id: logId,
    aktor: sumber
  }
}];
`
    }
  }
});

const halakan = switchCase({
  version: 3.5,
  config: {
    name: 'Halakan Jawapan',
    parameters: {
      mode: 'rules',
      rules: {
        values: [
          {
            outputKey: 'sah',
            conditions: {
              options: { caseSensitive: false, leftValue: '', typeValidation: 'strict' },
              conditions: [
                {
                  leftValue: expr('{{ $json.status }}'),
                  operator: { type: 'string', operation: 'equals' },
                  rightValue: 'ok'
                }
              ],
              combinator: 'and'
            }
          }
        ]
      },
      options: { fallbackOutput: 'extra', renameFallbackOutput: 'ditolak' }
    }
  }
});

const jawabSah = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Jawab 200',
    parameters: {
      respondWith: 'firstIncomingItem',
      options: {
        responseCode: 200,
        responseHeaders: {
          entries: [
            { name: 'x-tuah-workflow', value: 'GERAK-01' },
            { name: 'x-tuah-kontrak', value: '1' }
          ]
        }
      }
    }
  }
});

const jawabRalat = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Jawab Ralat',
    parameters: {
      respondWith: 'firstIncomingItem',
      options: {
        responseCode: expr('{{ $json.kod }}'),
        responseHeaders: {
          entries: [{ name: 'x-tuah-workflow', value: 'GERAK-01' }]
        }
      }
    }
  }
});

const catatAudit = node({
  type: 'n8n-nodes-base.dataTable',
  version: 1.1,
  config: {
    name: 'Catat Audit',
    parameters: {
      resource: 'row',
      operation: 'insert',
      dataTableId: { __rl: true, mode: 'list', value: 'TUAH_Audit', cachedResultName: 'TUAH_Audit' },
      columns: {
        mappingMode: 'defineBelow',
        value: {
          log_id: expr('{{ $json.log_id }}'),
          masa: expr('{{ $json.masa_myt }}'),
          workflow: expr('{{ $json.workflow }}'),
          command: expr('{{ $json.command }}'),
          status: expr('{{ $json.status }}'),
          butiran: expr('{{ $json.mesej }}'),
          aktor: expr('{{ $json.aktor }}')
        },
        schema: [
          { id: 'log_id', displayName: 'log_id', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'masa', displayName: 'masa', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'workflow', displayName: 'workflow', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'command', displayName: 'command', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'status', displayName: 'status', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'butiran', displayName: 'butiran', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true },
          { id: 'aktor', displayName: 'aktor', required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true }
        ]
      }
    }
  }
});

export default workflow('gerak-01', 'GERAK-01 Intelligent Command Router')
  .add(terimaArahan)
  .to(ambilKonfigurasi)
  .to(benteng)
  .to(
    halakan
      .onCase(0, jawabSah.to(catatAudit))
      .onCase(1, jawabRalat.to(catatAudit))
  )
  .group('Benteng & Penghalaan', [benteng, halakan], {
    description: 'Sahkan token, fahami arahan, halakan jawapan 200 atau ralat'
  });
