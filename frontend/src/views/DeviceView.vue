<script setup>
import { ref } from 'vue'
import { useRouter} from 'vue-router';
import { GET, DELETE } from "@/request.js"
const router = useRouter();

const deviceGroups = ref({});

async function deleteDeviceGroup(deviceGroupId){
  await DELETE("/api/device_groups/" + deviceGroupId);
  await getDeviceGroups();
}

async function getDeviceGroups(){
  deviceGroups.value = await GET("/api/device_groups");
}

const loading = ref(true);

async function populate(){
  if (!loading.value){
    return;
  }
  await getDeviceGroups();
  loading.value = false;
}

populate();

</script>

<template>
  <h1>Device Groups:</h1>
  <button @click="router.push('/devices/add')">Add Device Group</button>
  <div v-if="!loading">
    <div v-for="(deviceGroup, deviceGroupId) in deviceGroups" class="alarm-container">
      <div class="vertical-container-element">
        <div class="button_description"> Name: </div> <div> {{ deviceGroup.name }} </div>
      </div>
      <div class="vertical-container-element horizontal-container-element">
        <div class="button_description"> IEEE Address(es): </div>
        <div v-for="deviceAddress in deviceGroup.ieee_addresses.sort()"> 
          <div>
            {{ deviceAddress}} 
          </div>
        </div>
      </div>
      <div class="vertical-container-element">
        <div class="button_description"> Type: </div> <div> {{ deviceGroup.type }} </div>
      </div>
      <button @click="router.push('/devices/edit/' + deviceGroupId)">Edit Device Group</button>
      <button @click="deleteDeviceGroup(deviceGroupId)">Delete device</button>
    </div>
  </div>


</template>
