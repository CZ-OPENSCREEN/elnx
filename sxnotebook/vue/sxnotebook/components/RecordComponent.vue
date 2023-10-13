<template>
    <div class="entry-buttons flex items-center grid-gap-025">
        <!-- <q-btn color="sx-black" icon="far fa-history">
            <div class="flex items-center sx-count bg-sx-white text-sx-black">3</div>
            <q-tooltip>Show history</q-tooltip>
        </q-btn> -->
        <q-btn color="warning" icon="far fa-edit" @click="$emit('addRecord', record)">
            <q-tooltip>Edit record</q-tooltip>
        </q-btn>
        <!-- <q-btn color="sx-red"><q-icon name="far fa-trash-alt"></q-icon><q-tooltip>Delete record</q-tooltip></q-btn> -->
    </div>
    <div class="d-grid grid-gap-15" v-html="record.latest.text">
    </div>
    <div class="flex">
        <div>
            <template  :key="f.id" v-for="f in record.latest.files">
                <q-icon name="far fa-file"></q-icon>
                <span>{{f.name}}</span>
            </template>
        </div>

    </div>
</template>

<style scoped>
    .entry-buttons{
        position: absolute;
        top: 0px;
        right: 0px;
    }
</style>

<script>
    export default {
        props: ["record"],
        emits: ["addRecord"],
        setup(props){
            console.log(props);
        }
    }
</script>