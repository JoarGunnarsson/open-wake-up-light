<script setup>
import { ref } from 'vue';
import { useRouter} from 'vue-router';
import { GET, DELETE } from "@/request.js";
import { getSortedDeviceGroupIds } from "@/utils.js";

const router = useRouter();

const deviceGroups = ref({});
const configuredDeviceIds = ref([]);

async function deleteDeviceGroup(deviceGroupId){
  await DELETE("/api/device_groups/" + deviceGroupId);
  await getDeviceGroups();
}

async function getDeviceGroups(){
  deviceGroups.value = await GET("/api/device_groups");
  configuredDeviceIds.value = getSortedDeviceGroupIds(deviceGroups.value);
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
    <div v-for="deviceGroupId in configuredDeviceIds" class="alarm-container">
      <div class="vertical-container-element">
        <div class="button_description"> Name: </div> <div> {{ deviceGroups[deviceGroupId].name }} </div>
      </div>
      <div class="vertical-container-element horizontal-container-element">
        <div class="button_description"> IEEE Address(es): </div>
        <div v-for="deviceAddress in deviceGroups[deviceGroupId].ieee_addresses.sort()"> 
          <div>
            {{ deviceAddress}} 
          </div>
        </div>
      </div>
      <div class="vertical-container-element">
        <div class="button_description"> Type: </div> <div> {{ deviceGroups[deviceGroupId].type }} </div>
      </div>
      <button @click="router.push('/devices/edit/' + deviceGroupId)">Edit Device Group</button>
      <button @click="deleteDeviceGroup(deviceGroupId)">Delete device</button>
    </div>
  </div>


</template>
