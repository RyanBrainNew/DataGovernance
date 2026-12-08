package cn.iocoder.yudao.module.checkup.service;

import cn.iocoder.yudao.framework.common.exception.ServiceException;
import cn.iocoder.yudao.framework.security.core.util.SecurityFrameworkUtils;
import cn.iocoder.yudao.framework.tenant.core.context.TenantContextHolder;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import jakarta.annotation.Resource;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.util.UriComponentsBuilder;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/**
 * 体检微服务客户端。
 *
 * <p>芋道只作为统一入口：登录、RBAC、租户、审计操作人都在芋道侧完成；
 * 体检域的数据仍然由独立的 FastAPI 服务持有。</p>
 */
@Component
public class CheckupServiceClient {

    private static final String HEADER_INTERNAL_TOKEN = "X-Checkup-Internal-Token";
    private static final String HEADER_ACTOR = "X-Actor";
    private static final String HEADER_TENANT = "X-Tenant-Id";

    @Resource
    private RestTemplate restTemplate;
    @Resource
    private ObjectMapper objectMapper;

    @Value("${yudao.checkup.base-url:http://127.0.0.1:8000}")
    private String baseUrl;

    @Value("${yudao.checkup.internal-token:dev-checkup-token}")
    private String internalToken;

    public JsonNode getMeta() {
        return request(HttpMethod.GET, url("/api/meta"), null);
    }

    public JsonNode listProjects(String q, String status, Integer limit, Integer offset) {
        UriComponentsBuilder builder = UriComponentsBuilder.fromHttpUrl(url("/api/projects"))
                .queryParam("limit", limit == null ? 50 : limit)
                .queryParam("offset", offset == null ? 0 : offset);
        if (StringUtils.hasText(q)) {
            builder.queryParam("q", q);
        }
        if (StringUtils.hasText(status)) {
            builder.queryParam("status", status);
        }
        return request(HttpMethod.GET, builder.build().toUriString(), null);
    }

    public JsonNode getProject(String id) {
        return request(HttpMethod.GET, url("/api/projects/{id}"), null, id);
    }

    public JsonNode getProjectAudit(String id) {
        return request(HttpMethod.GET, url("/api/projects/{id}/audit"), null, id);
    }

    public JsonNode getWorkbench(String id) {
        return request(HttpMethod.GET, url("/api/projects/{id}/workbench"), null, id);
    }

    public JsonNode createProject(ObjectNode body) {
        return request(HttpMethod.POST, url("/api/projects"), body);
    }

    public JsonNode updateProject(String id, ObjectNode body) {
        return request(HttpMethod.PUT, url("/api/projects/{id}"), body, id);
    }

    public JsonNode activateProject(String id, boolean acknowledgeWarnings) {
        ObjectNode body = objectMapper.createObjectNode()
                .put("acknowledge_warnings", acknowledgeWarnings);
        return request(HttpMethod.POST, url("/api/projects/{id}/activate"), body, id);
    }

    public JsonNode archiveProject(String id) {
        return request(HttpMethod.POST, url("/api/projects/{id}/archive"), null, id);
    }

    public JsonNode listSources(String projectId, String q, String status, Integer limit, Integer offset) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(url("/api/projects/" + projectId + "/sources"))
                .queryParam("limit", limit == null ? 50 : limit)
                .queryParam("offset", offset == null ? 0 : offset);
        if (StringUtils.hasText(q)) {
            builder.queryParam("q", q);
        }
        if (StringUtils.hasText(status)) {
            builder.queryParam("status", status);
        }
        return request(HttpMethod.GET, builder.build().toUriString(), null);
    }

    public JsonNode getSource(String projectId, String id) {
        return request(HttpMethod.GET, url("/api/projects/" + projectId + "/sources/" + id), null);
    }

    public JsonNode createSource(String projectId, ObjectNode body) {
        return request(HttpMethod.POST, url("/api/projects/" + projectId + "/sources"), body);
    }

    public JsonNode previewSource(String projectId, String sourceId, ObjectNode body) {
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/sources/" + sourceId + "/preview"),
                body
        );
    }

    public JsonNode testSource(String projectId, String sourceId) {
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/sources/" + sourceId + "/test"),
                null
        );
    }

    public JsonNode suggestSourceMapping(String projectId, String sourceId, ObjectNode body) {
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/sources/" + sourceId + "/mapping"),
                body
        );
    }

    public JsonNode confirmSourceAssets(String projectId, String sourceId, ObjectNode body) {
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/sources/" + sourceId + "/confirm"),
                body
        );
    }

    public JsonNode getSourceAudit(String projectId, String id) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/sources/" + id + "/audit"),
                null
        );
    }

    public JsonNode listAssets(
            String projectId, String q, String sourceId, String domain,
            String sensitivityLevel, Integer limit, Integer offset) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(url("/api/projects/" + projectId + "/assets"))
                .queryParam("limit", limit == null ? 50 : limit)
                .queryParam("offset", offset == null ? 0 : offset);
        if (StringUtils.hasText(q)) {
            builder.queryParam("q", q);
        }
        if (StringUtils.hasText(sourceId)) {
            builder.queryParam("source_id", sourceId);
        }
        if (StringUtils.hasText(domain)) {
            builder.queryParam("domain", domain);
        }
        if (StringUtils.hasText(sensitivityLevel)) {
            builder.queryParam("sensitivity_level", sensitivityLevel);
        }
        return request(HttpMethod.GET, builder.build().toUriString(), null);
    }

    public JsonNode getAsset(String projectId, String id) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/assets/" + id),
                null
        );
    }

    public JsonNode getRuleCatalog() {
        return request(HttpMethod.GET, url("/api/rules"), null);
    }

    public JsonNode runScan(String projectId, ObjectNode body) {
        return request(HttpMethod.POST, url("/api/projects/" + projectId + "/scans"), body);
    }

    public JsonNode listScans(String projectId, Integer limit, Integer offset) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(url("/api/projects/" + projectId + "/scans"))
                .queryParam("limit", limit == null ? 50 : limit)
                .queryParam("offset", offset == null ? 0 : offset);
        return request(HttpMethod.GET, builder.build().toUriString(), null);
    }

    public JsonNode getScan(String projectId, String id) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/scans/" + id),
                null
        );
    }

    public JsonNode getScanRuns(String projectId, String id) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/scans/" + id + "/runs"),
                null
        );
    }

    public JsonNode retryScan(String projectId, String id) {
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/scans/" + id + "/retry"),
                null
        );
    }

    public JsonNode listFindings(
            String projectId, String scanId, String severity, String status,
            String ruleId, String system, String q, Integer limit, Integer offset) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(url("/api/projects/" + projectId + "/findings"))
                .queryParam("limit", limit == null ? 100 : limit)
                .queryParam("offset", offset == null ? 0 : offset);
        if (StringUtils.hasText(scanId)) {
            builder.queryParam("scan_id", scanId);
        }
        if (StringUtils.hasText(severity)) {
            builder.queryParam("severity", severity);
        }
        if (StringUtils.hasText(status)) {
            builder.queryParam("status", status);
        }
        if (StringUtils.hasText(ruleId)) {
            builder.queryParam("rule_id", ruleId);
        }
        if (StringUtils.hasText(system)) {
            builder.queryParam("system", system);
        }
        if (StringUtils.hasText(q)) {
            builder.queryParam("q", q);
        }
        return request(HttpMethod.GET, builder.build().toUriString(), null);
    }

    public JsonNode getFinding(String projectId, String id) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/findings/" + id),
                null
        );
    }

    public JsonNode updateFinding(String projectId, String id, Object body) {
        return request(
                HttpMethod.PUT,
                url("/api/projects/" + projectId + "/findings/" + id),
                body
        );
    }

    public JsonNode listFindingEvents(String projectId, String id) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/findings/" + id + "/events"),
                null
        );
    }

    public JsonNode generateReport(String projectId, String scanId) {
        ObjectNode body = objectMapper.createObjectNode();
        body.put("scan_id", scanId == null ? "" : scanId);
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/reports"),
                body
        );
    }

    public JsonNode listReports(String projectId, Integer limit) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(url("/api/projects/" + projectId + "/reports"))
                .queryParam("limit", limit == null ? 50 : limit);
        return request(HttpMethod.GET, builder.build().toUriString(), null);
    }

    public JsonNode getReport(String projectId, String id) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/reports/" + id),
                null
        );
    }

    public JsonNode retryReport(String projectId, String id) {
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/reports/" + id + "/retry"),
                null
        );
    }

    public String getReportHtml(String projectId, String id) {
        HttpHeaders headers = buildHeaders();
        headers.setAccept(java.util.List.of(MediaType.TEXT_HTML));
        try {
            ResponseEntity<String> response = restTemplate.exchange(
                    url("/api/projects/" + projectId + "/reports/" + id + "/html"),
                    HttpMethod.GET,
                    new HttpEntity<>(headers),
                    String.class
            );
            return response.getBody();
        } catch (HttpStatusCodeException ex) {
            throw new ServiceException(400, extractMessage(ex));
        } catch (ResourceAccessException ex) {
            throw new ServiceException(500, "体检微服务不可用，请确认 FastAPI 已启动");
        }
    }

    public byte[] getReportPdf(String projectId, String id) {
        HttpHeaders headers = buildHeaders();
        headers.setAccept(java.util.List.of(MediaType.APPLICATION_PDF));
        try {
            ResponseEntity<byte[]> response = restTemplate.exchange(
                    url("/api/projects/" + projectId + "/reports/" + id + "/pdf"),
                    HttpMethod.GET,
                    new HttpEntity<>(headers),
                    byte[].class
            );
            return response.getBody();
        } catch (HttpStatusCodeException ex) {
            throw new ServiceException(400, extractMessage(ex));
        } catch (ResourceAccessException ex) {
            throw new ServiceException(500, "体检微服务不可用，请确认 FastAPI 已启动");
        }
    }

    public JsonNode createDelivery(String projectId, String reportId) {
        return request(
                HttpMethod.POST,
                url("/api/projects/" + projectId + "/reports/" + reportId + "/delivery"),
                null
        );
    }

    public JsonNode getDelivery(String projectId, String reportId) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/reports/" + reportId + "/delivery"),
                null
        );
    }

    public JsonNode confirmDelivery(String token, ObjectNode body) {
        return request(
                HttpMethod.POST,
                url("/api/delivery/" + token + "/confirm"),
                body
        );
    }

    public JsonNode getAgentExamples() {
        return request(HttpMethod.GET, url("/api/agent/examples"), null);
    }

    public JsonNode getAgentMcpStatus() {
        return request(HttpMethod.GET, url("/api/agent/mcp-status"), null);
    }

    public JsonNode getAgentProjectStatus(String projectId) {
        return request(
                HttpMethod.GET,
                url("/api/projects/" + projectId + "/agent-status"),
                null
        );
    }

    public JsonNode createAgentSession(String projectId) {
        ObjectNode body = objectMapper.createObjectNode().put("project_id", projectId);
        return request(HttpMethod.POST, url("/api/agent/sessions"), body);
    }

    public JsonNode sendAgentMessage(String sessionId, String message) {
        ObjectNode body = objectMapper.createObjectNode().put("message", message);
        return request(
                HttpMethod.POST,
                url("/api/agent/sessions/" + sessionId + "/messages"),
                body
        );
    }

    public JsonNode confirmAgent(String confirmationId) {
        return request(
                HttpMethod.POST,
                url("/api/agent/confirmations/" + confirmationId + "/commit"),
                null
        );
    }

    public JsonNode getAgentTrace(String projectId, Integer limit) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(url("/api/agent/trace"))
                .queryParam("project_id", projectId)
                .queryParam("limit", limit == null ? 50 : limit);
        return request(HttpMethod.GET, builder.build().toUriString(), null);
    }

    private JsonNode request(HttpMethod method, String rawUrl, Object body, Object... uriVariables) {
        HttpHeaders headers = buildHeaders();
        HttpEntity<?> entity = new HttpEntity<>(body, headers);
        try {
            ResponseEntity<JsonNode> response = restTemplate.exchange(
                    rawUrl, method, entity, JsonNode.class, uriVariables);
            return response.getBody();
        } catch (HttpStatusCodeException ex) {
            throw new ServiceException(400, extractMessage(ex));
        } catch (ResourceAccessException ex) {
            throw new ServiceException(500, "体检微服务不可用，请确认 FastAPI 已启动并检查 yudao.checkup.base-url");
        }
    }

    private HttpHeaders buildHeaders() {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setAccept(java.util.List.of(MediaType.APPLICATION_JSON));
        headers.set(HEADER_INTERNAL_TOKEN, internalToken);
        headers.set(HEADER_ACTOR, encodeActor());
        headers.set(HEADER_TENANT, currentTenantId());
        return headers;
    }

    private String extractMessage(HttpStatusCodeException ex) {
        try {
            JsonNode root = objectMapper.readTree(ex.getResponseBodyAsString());
            String message = root.path("error").path("message").asText(null);
            if (StringUtils.hasText(message)) {
                return message;
            }
        } catch (Exception ignored) {
            // 响应不是体检服务的标准错误结构，回退到 HTTP 状态。
        }
        return "调用体检服务失败（HTTP " + ex.getStatusCode().value() + "）";
    }

    private String encodeActor() {
        String nickname = SecurityFrameworkUtils.getLoginUserNickname();
        Long userId = SecurityFrameworkUtils.getLoginUserId();
        String actor = (StringUtils.hasText(nickname) ? nickname : "yudao-user")
                + "#" + (userId == null ? "unknown" : userId);
        return URLEncoder.encode(actor, StandardCharsets.UTF_8);
    }

    private String currentTenantId() {
        Long tenantId = TenantContextHolder.getTenantId();
        return tenantId == null ? "1" : String.valueOf(tenantId);
    }

    private String url(String path) {
        String base = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) : baseUrl;
        return base + path;
    }
}
