// LETTURA DEL MODELLO dai byte del file (pagina e officina). Le coordinate restano quelle del file: niente ricentrature,
// così un punto salvato nel fascicolo vale per ogni vista. Solo se il modello è alto più di 20 m lo si considera in
// centimetri (×0,01) e oltre 200 m in millimetri (×0,001), come il cantiere.
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { FBXLoader } from 'three/examples/jsm/loaders/FBXLoader.js'
import { OBJLoader } from 'three/examples/jsm/loaders/OBJLoader.js'
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js'

export interface ModelloLetto { oggetto: THREE.Object3D; scala: number; triangoli: number; box: THREE.Box3 }

export async function leggiModello (nome: string, byte: Uint8Array): Promise<ModelloLetto> {
  const est = nome.toLowerCase().split('.').pop()
  const buf = byte.buffer.slice(byte.byteOffset, byte.byteOffset + byte.byteLength) as ArrayBuffer
  let o: THREE.Object3D
  if (est === 'glb' || est === 'gltf') o = (await new GLTFLoader().parseAsync(buf, '')).scene
  else if (est === 'fbx') o = new FBXLoader().parse(buf, '')
  else if (est === 'obj') o = new OBJLoader().parse(new TextDecoder().decode(byte))
  else if (est === 'stl') o = new THREE.Mesh(new STLLoader().parse(buf), new THREE.MeshStandardMaterial({ color: 0x9a9a9a }))
  else throw new Error(`Formato non letto: .${est}`)
  o.updateMatrixWorld(true)
  const h = new THREE.Box3().setFromObject(o).getSize(new THREE.Vector3()).y
  const scala = h > 200 ? 0.001 : h > 20 ? 0.01 : 1
  if (scala !== 1) { o.scale.multiplyScalar(scala); o.updateMatrixWorld(true) }
  let triangoli = 0
  o.traverse((m) => {
    const me = m as THREE.Mesh
    if (!me.isMesh) return
    if (!me.geometry.attributes.normal) me.geometry.computeVertexNormals()
    triangoli += (me.geometry.index ? me.geometry.index.count : me.geometry.attributes.position.count) / 3
  })
  return { oggetto: o, scala, triangoli, box: new THREE.Box3().setFromObject(o) }
}
