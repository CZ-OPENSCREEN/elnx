<template>
    <q-td :props="props">
        <div class="q-ma-xs" v-for="p in screeners" :key="p.id" style="cursor: pointer;">
            {{p.user.fullname}}
          <q-popup-proxy>
            <q-banner>
              <span class="row">{{p.user.fullname}}</span>
              <span class="row" v-if="p.user.email">{{ p.user.email }}</span>
              <span class="row" v-if="p.user.phone_numbers"><template v-for="number in p.user.phone_numbers"><template v-if="index > 0">,</template>{{number}}</template></span>
              <span class="row">{{ p.organization.name }}</span>
            </q-banner>
          </q-popup-proxy>
        </div>
    </q-td>
</template>

<script>
    import {computed, toRefs} from "vue";
    export default {
        props: ["props", "roles"],
        setup(props) {
            const {props:ps, roles} = toRefs(props);
            console.log(roles);
            const screeners = computed(() => {
                return ps.value.value.filter((role) => {return roles.value.includes(role.role)});
            });
            return {screeners}
        }
    }
</script>