<script setup>
import { ref } from 'vue'
import { GET, PUT, POST } from "../request.js"
import { useRouter} from 'vue-router';

const router = useRouter();
const props = defineProps(["name"]);

const deviceName = ref("");

const editMode = props.name != null;
if (editMode){
  deviceName.value = props.name;
}

const unassignedDevices = ref([]);

const data = ref({
    ieee_addresses: [],
    type: null,
});


async function getUnassignedDevices(){
  const result = await GET("/api/available_device_addresses");
  result.forEach((element) => { if (!data.value.ieee_addresses.includes(element)){unassignedDevices.value.push(element)}});
}

async function fillDeviceData(){
  if (deviceName.value == null){
    return;
  }
  const result = await GET("/api/devices/" + deviceName.value);
  data.value.ieee_addresses = result.ieee_addresses;
  data.value.type = result.type;
}

function sortUnassignedDevices(){
  unassignedDevices.value.sort();
}

function addDevice(){
  if (unassignedDevices.value.length == 0){
    return;
  }
  
  data.value.ieee_addresses.push(unassignedDevices.value[0]);
  unassignedDevices.value.splice(0, 1);
}

function changeDevice(oldDevice, newDevice){
  const oldDeviceIndex = data.value.ieee_addresses.indexOf(oldDevice);
  const newDeviceIndex = unassignedDevices.value.indexOf(newDevice);

  if (oldDeviceIndex == -1 || newDeviceIndex == -1){
    return;
  }

  data.value.ieee_addresses.splice(oldDeviceIndex, 1, newDevice);
  unassignedDevices.value.splice(newDeviceIndex, 1, oldDevice);
  sortUnassignedDevices();
}

function removeDevice(index){
  if (data.value.ieee_addresses.length == 0){
    return;
  }

  unassignedDevices.value.push(data.value.ieee_addresses[index]);
  data.value.ieee_addresses.splice(index, 1);
  sortUnassignedDevices();
}

async function updateDevice(){
  if (deviceName.value == ""){
    return;
  }

  let url = "/api/devices/" + deviceName.value;
  
  await PUT(url, data.value);
  close();
}

async function createDevice(){
  if (deviceName.value == ""){
    return;
  }

  let url = "/api/devices/create";
  data.value.device_name = deviceName.value;
  await POST(url, data.value);
  close();
}

function close() {
  router.back();
}

const loading = ref(true);

async function populate(){
  if (!loading.value){
    return;
  }
  
  if (editMode){
    await fillDeviceData();
  }
  
  await getUnassignedDevices();

  if (!editMode && unassignedDevices.value.length > 0){
    addDevice();
  }
  loading.value = false;  
}

populate();

</script>

<template>
  <div v-if="!loading" class="alarm-edit">
    <h1 v-if="editMode">Edit device:</h1>
    <h1 v-else>Add a device:</h1>

    <div>
      <div class="vertical-container-element">
        <div class="button_description">Name:</div> 
        <input v-if="!editMode" v-model="deviceName" type="text"/>
        <div v-else> {{ deviceName }}</div>
      </div>
      
      <div class="horizontal-container vertical-container-element">
        <div class="button_description">IEEE Address(es):</div> 

        <div v-for="value, index in data.ieee_addresses.sort()" class="small-border-container horizontal-container-element">
          <select @change="changeDevice(value, $event.target.value)" :value="data.ieee_addresses[index]">
            <option v-for="deviceAddress in [...unassignedDevices, value]" :key="deviceAddress"> {{ deviceAddress }}</option>
          </select>
          <button v-if="data.ieee_addresses.length > 1" @click="removeDevice(index)">x</button>
        </div>
      </div>
      <div>
        <button @click="addDevice()" class="vertical-container-element">+</button>
      </div>
    </div>

    <button v-if="editMode" @click="updateDevice()">Save</button>
    <button v-else @click="createDevice()">Save</button>
    <button @click="close()">Cancel</button>
  </div>

</template>
