<script setup>
import { ref } from 'vue'
import { GET, PUT } from "../request.js"
import { useRouter} from 'vue-router';

const router = useRouter();
const props = defineProps(["name"]);

const chosenDevice = ref("");

const editMode = props.name != null;
if (editMode){
  chosenDevice.value = props.name;
}


const unassignedDevices = ref([]);

const data = ref({
    ieee_address: "",
    type: null,
});


async function getUnassignedDevices(){
  return GET("/api/unassigned_devices");
}


async function fillDeviceData(){
  if (editMode){
    data.value = await GET("/api/devices/" + props.name);
  }
}

const loading = ref(true);

async function populate(){
  if (!loading.value){
    return;
  }

  unassignedDevices.value = await getUnassignedDevices();
  await fillDeviceData();
  if (!editMode && unassignedDevices.value.length > 0){
    data.value.ieee_address = unassignedDevices.value[0];
  }
  loading.value = false;  
}

populate();


async function updateDevice(deviceName){
  if (!deviceName){
    return;
  }
  
  let url = "/api/devices/" + deviceName;
  await PUT(url, data.value);
  close();
}


function close() {
  router.back();
}

</script>

<template>
  <div v-if="!loading" class="alarm-edit">
    <h1 v-if="editMode">Edit device:</h1>
    <h1 v-else>Add a device:</h1>
    <div>
      Name: {{ chosenDevice }}
    </div>
    <div>
      Address: {{ data.ieee_address }}
    </div>

    <div>
      <div class="button_description">Name:</div> <input v-model="chosenDevice" type="text"/>

      <div v-if="editMode">
         <div class="button_description">IEEE Address:</div> <div> {{ data.ieee_address }}</div> 
      </div>
      <div v-else>
        <div class="button_description">IEEE Address:</div> 
        <select v-model="data.ieee_address">
          <option v-for="deviceAddress in unassignedDevices" :key="deviceAddress"> {{ deviceAddress }}</option>
        </select>
       </div>
      
    </div>

    <button v-if="editMode" @click="updateDevice(chosenDevice)">Save</button>
    <button v-else @click="updateDevice(chosenDevice)">Save</button>
    <button @click="close()">Cancel</button>
  </div>

</template>
