import os,struct,subprocess,tempfile,unittest
from pathlib import Path
from ttv.models.studio_models import llama_server
from ttv.models.model_library import verify_gguf_shards

class NativeShardIntegrityTests(unittest.TestCase):
    @unittest.skipUnless(os.name=='nt','Windows native runtime verification')
    def test_real_official_split_preserves_payload_and_corruption_is_rejected(self):
        binary=llama_server().with_name('llama-gguf-split.exe')
        if not binary.is_file():self.skipTest('Explicit installed CPU runtime required')
        def string(value):
            b=value.encode();return struct.pack('<Q',len(b))+b
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'tiny.gguf'
            metadata=string('general.architecture')+struct.pack('<I',8)+string('llama')+string('tokenizer.chat_template')+struct.pack('<I',8)+string('{{ messages }}')
            descriptors=b''.join(string(name)+struct.pack('<IQIQ',1,2,0,offset) for name,offset in [('weights.a',0),('weights.b',32)])
            header=b'GGUF'+struct.pack('<IQQ',3,2,2)+metadata+descriptors
            header+=bytes((-len(header))%32);source.write_bytes(header+struct.pack('<ff',1.,2.)+bytes(24)+struct.pack('<ff',3.,4.))
            subprocess.run([str(binary),'--split-max-tensors','1',str(source),str(root/'native')],check=True,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            first=root/'native-00001-of-00002.gguf';result=verify_gguf_shards(source,first)
            self.assertTrue(result['all_tensor_payloads_identical']);self.assertEqual(result['tensor_count'],2)
            second=root/'native-00002-of-00002.gguf';data=bytearray(second.read_bytes());offset=data.rfind(struct.pack('<ff',3.,4.));self.assertGreaterEqual(offset,0);data[offset]^=1;second.write_bytes(data)
            with self.assertRaisesRegex(ValueError,'integrity mismatch'):verify_gguf_shards(source,first)
