<template>
    <q-td :props="props">
        <div class="flex itemx-center grid-gap-025" style="max-width: 250px;">
            <q-chip clickable dense class="q-ma-none cursor-pointer fs-07 lh-1" v-for="p in screeners" :key="p.id" @click="onClick(p.user.id)" style="width: fit-content;">
                <i v-if="p.role == 'supervisor'" class="far fa-user-crown"></i>
                <i v-else-if="p.role == 'screener'" class="far fa-user-cog"></i>
                <i v-else-if="p.role == 'collaborator'" class="far fa-id-card-alt"></i>
            
                <span class="q-ml-xs fw-500">{{p.user.fullname}}</span>
                <!-- <template v-if="!roles">
                    <span>
                        <strong>
                            {{p.role.substr(0, 1).toUpperCase()}}
                        </strong>
                        <q-tooltip>{{p.role}}</q-tooltip>
                    </span>
                </template> -->
              <q-tooltip>{{ p.role }}</q-tooltip>
              <q-popup-proxy v-if="clickAction == 'contact'">
                <q-banner>
                  <span class="row">{{p.user.fullname}}</span>
                  <span class="row" v-if="p.user.email">{{ p.user.email }}</span>
                  <span class="row" v-if="p.user.phone_numbers"><template v-for="number in p.user.phone_numbers"><template v-if="index > 0">,</template>{{number}}</template></span>
                  <span class="row">{{ p.organization.name }}</span>
                </q-banner>
              </q-popup-proxy>
            </q-chip>
        </div>
    </q-td>
</template>

<script>
    import {computed, toRefs} from "vue";
    export default {
        props: {
            props: Object, 
            roles: Array,
            clickAction: {
                type: String,
                default: "contact" // or 'filter'
            }
        },
        emits: ["addFilter"],
        setup(props, {emit}) {
            const {props:ps, roles, clickAction} = toRefs(props);
            const screeners = computed(() => {
                const rls = ps.value.row.roles
                if(roles.value && roles.value.length){
                    return rls.filter((role) => {return roles.value.includes(role.role)});
                }
                else{
                    return rls;
                }
            });

            function onClick(uid){
                if(clickAction.value == 'filter'){
                    emit("addFilter", "people", {value: [uid]});
                }
            }

            return {
                screeners, onClick
            }
        }
    }
</script>