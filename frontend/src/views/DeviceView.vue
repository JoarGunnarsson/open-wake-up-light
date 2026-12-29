<script setup>
import { ref } from 'vue'
import { useRouter} from 'vue-router';
import { GET, PUT, DELETE } from "@/request.js"
const router = useRouter();

const devices = ref({});

async function deleteDevice(deviceName){
  await DELETE("/api/devices/" + deviceName);
  await getDevices();
}

async function getDevices(){
  devices.value = await GET("/api/devices");
}

const loading = ref(true);

async function populate(){
  if (!loading.value){
    return;
  }
  await getDevices();
  loading.value = false;
}

populate();

</script>

<template>
  <h1>Devices:</h1>
  <button @click="router.push('/devices/add')">Add Device</button>
  <div v-if="!loading">
    <div v-for="(value, key) in devices" class="alarm-container">
      <div>
        <div class="button_description"> Name: </div> <div> {{ key }} </div>
      </div>
      <div>
        <div class="button_description"> IEEE Address(es): </div>
        <div v-for="deviceAddress in value.ieee_addresses.sort()" class="horizontal-container-element"> 
          <div class="vertical-container-element">
            {{ deviceAddress}} 
          </div>
        </div>
      </div>
      <div v-if="value.type != null">
        <div class="button_description"> Device type: </div> <div> {{ value.type }} </div>
      </div>
      <button @click="router.push('/devices/edit/' + key)">Edit device</button>
      <button @click="deleteDevice(key)">Delete device</button>
    </div>
  </div>


</template>
