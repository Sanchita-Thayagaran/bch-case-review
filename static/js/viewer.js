import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const container = document.getElementById("viewer");
container.style.width = "100%";
container.style.height = "500px";

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf0f4f8);

const camera = new THREE.PerspectiveCamera(
  45, container.clientWidth / container.clientHeight, 0.1, 100
);
camera.position.set(0, 0, 10);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(container.clientWidth, container.clientHeight);
container.appendChild(renderer.domElement);

scene.add(new THREE.AmbientLight(0xffffff, 0.6));
const light = new THREE.DirectionalLight(0xffffff, 1);
light.position.set(5, 5, 5);
scene.add(light);

const knee = new THREE.Group();

function addPart(name, geometry, color, y) {
  const material = new THREE.MeshStandardMaterial({ color, transparent: true });
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = name;
  mesh.position.y = y;
  knee.add(mesh);
  return mesh;
}

addPart("Femur", new THREE.CylinderGeometry(0.5, 0.6, 3, 32), 0xe8dcc4, 1.8);
addPart("Cartilage", new THREE.CylinderGeometry(0.65, 0.65, 0.15, 32), 0x7fb3d5, 0.2);
addPart("Tibia", new THREE.CylinderGeometry(0.6, 0.45, 3, 32), 0xd9c9a8, -1.4);
const kneecap = addPart("Kneecap", new THREE.SphereGeometry(0.35, 32, 16), 0xc0a080, 0.3);
kneecap.position.z = 0.75;

scene.add(knee);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

window.addEventListener("resize", () => {
  camera.aspect = container.clientWidth / container.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(container.clientWidth, container.clientHeight);
});

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();