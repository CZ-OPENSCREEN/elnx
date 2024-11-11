<template>
	<q-chip class="ellipsis q-ma-none q-px-sm">
		<a target="_blank" :href="href(data)" class="lh-1 flex items-center grid-gap-05" v-if="data.value">
			<q-icon name="far fa-sitemap"></q-icon>
			{{data.label}} 
			<q-tooltip>Go to ontology</q-tooltip>
		</a>
		<template v-else>{{data.label}}</template>
		<q-tooltip v-if="data.label.length >= 20">{{data.label}}</q-tooltip>
	</q-chip>
</template>

<style scoped>
	a{
		text-decoration: none;
	}
</style>

<script>
	import {serviceTermHref} from "@screenx/ontology/components/composables";

	export default {
		props: ["data"],
		setup(props){
			return {
				href: serviceTermHref
			}
		}
	}
</script>
