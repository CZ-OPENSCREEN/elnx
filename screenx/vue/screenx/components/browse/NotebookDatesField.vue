<template>
    <q-td :props="props">
            <div>
                <q-chip
                    v-if="props.row.notebook.modified" size="sm" color="sx-dark-gray" dense class="fs-07 text-sx-white q-ma-none"
                    clickable @click="modClick(props.row.notebook.modified)"
                >
                    <div class="flex items-center lh-1 q-px-xs grid-gap-025">
                        <i class="far fa-edit"></i>{{ formatDate(props.row.notebook.modified) }}
                    </div>
                    <q-tooltip>Last edited</q-tooltip>
                </q-chip>
            </div>
            <div>
                <q-chip size="sm" color="sx-dark-blue" dense class="fs-07 text-sx-white q-ma-none" v-if="props.row.notebook.signed">
                    <div class="flex items-center lh-1 q-px-xs grid-gap-025">
                        <i class="far fa-file-signature"></i>
                            {{ formatDate(props.row.notebook.signed) }}
                    </div>
                    <q-tooltip>Last signed</q-tooltip>
                </q-chip>
            </div>
        

    </q-td>
</template>

<script>
    import {date} from "quasar";

    export default {
        props: ["props"],
        emits: ["addFilter"],
        setup(props, {emit}){            
            function formatDate(d){
                return date.formatDate(new Date(d), "YYYY-MM-DD HH:mm");
            }
            function modClick(d){
                emit(
                    'addFilter', 'notebook_dates',
                    {
                        date: date.formatDate(new Date(d), "YYYY/MM/DD")
                    }
                );
            }
            return {
                formatDate, modClick
            }
        }
    }
</script>