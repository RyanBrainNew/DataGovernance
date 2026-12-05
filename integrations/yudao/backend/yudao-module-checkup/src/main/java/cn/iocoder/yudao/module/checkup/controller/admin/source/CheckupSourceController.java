package cn.iocoder.yudao.module.checkup.controller.admin.source;

import cn.iocoder.yudao.framework.common.exception.ServiceException;
import cn.iocoder.yudao.framework.common.pojo.CommonResult;
import cn.iocoder.yudao.module.checkup.service.CheckupServiceClient;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.annotation.Resource;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.util.StringUtils;
import org.springframework.web.bind.annotation.*;

import static cn.iocoder.yudao.framework.common.pojo.CommonResult.success;

@Tag(name = "管理后台 - 数据接入与资产")
@RestController
@RequestMapping("/checkup/source")
public class CheckupSourceController {

    @Resource
    private CheckupServiceClient checkupServiceClient;

    @GetMapping("/list")
    @Operation(summary = "获得项目数据源列表")
    @PreAuthorize("@ss.hasPermission('checkup:source:query')")
    public CommonResult<JsonNode> getSourceList(
            @RequestParam("projectId") String projectId,
            @RequestParam(value = "q", required = false) String q,
            @RequestParam(value = "status", required = false) String status,
            @RequestParam(value = "limit", defaultValue = "50") Integer limit,
            @RequestParam(value = "offset", defaultValue = "0") Integer offset) {
        return success(checkupServiceClient.listSources(projectId, q, status, limit, offset));
    }

    @GetMapping("/get")
    @Operation(summary = "获得数据源详情")
    @PreAuthorize("@ss.hasPermission('checkup:source:query')")
    public CommonResult<JsonNode> getSource(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.getSource(projectId, id));
    }

    @GetMapping("/audit")
    @Operation(summary = "获得数据源审计日志")
    @PreAuthorize("@ss.hasPermission('checkup:source:query')")
    public CommonResult<JsonNode> getSourceAudit(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.getSourceAudit(projectId, id));
    }

    @PostMapping("/create")
    @Operation(summary = "登记文件、目录或 SFTP 数据源")
    @PreAuthorize("@ss.hasPermission('checkup:source:create')")
    public CommonResult<JsonNode> createSource(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        ObjectNode payload = body.deepCopy();
        payload.remove("project_id");
        return success(checkupServiceClient.createSource(projectId, payload));
    }

    @PostMapping("/preview")
    @Operation(summary = "脱敏预览数据源前 20 行")
    @PreAuthorize("@ss.hasPermission('checkup:source:query')")
    public CommonResult<JsonNode> previewSource(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String sourceId = required(body, "source_id");
        ObjectNode payload = body.deepCopy();
        payload.remove("project_id");
        payload.remove("source_id");
        return success(checkupServiceClient.previewSource(projectId, sourceId, payload));
    }

    @PostMapping("/test")
    @Operation(summary = "测试数据库只读连接")
    @PreAuthorize("@ss.hasPermission('checkup:source:query')")
    public CommonResult<JsonNode> testSource(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String sourceId = required(body, "source_id");
        return success(checkupServiceClient.testSource(projectId, sourceId));
    }

    @PostMapping("/mapping")
    @Operation(summary = "建议字段映射")
    @PreAuthorize("@ss.hasPermission('checkup:source:query')")
    public CommonResult<JsonNode> suggestMapping(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String sourceId = required(body, "source_id");
        ObjectNode payload = body.deepCopy();
        payload.remove("project_id");
        payload.remove("source_id");
        return success(checkupServiceClient.suggestSourceMapping(projectId, sourceId, payload));
    }

    @PostMapping("/confirm")
    @Operation(summary = "确认预览并生成资产")
    @PreAuthorize("@ss.hasPermission('checkup:source:manage')")
    public CommonResult<JsonNode> confirmAssets(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String sourceId = required(body, "source_id");
        ObjectNode payload = body.deepCopy();
        payload.remove("project_id");
        payload.remove("source_id");
        return success(checkupServiceClient.confirmSourceAssets(projectId, sourceId, payload));
    }

    @GetMapping("/asset/list")
    @Operation(summary = "获得资产列表")
    @PreAuthorize("@ss.hasPermission('checkup:asset:query')")
    public CommonResult<JsonNode> getAssetList(
            @RequestParam("projectId") String projectId,
            @RequestParam(value = "q", required = false) String q,
            @RequestParam(value = "sourceId", required = false) String sourceId,
            @RequestParam(value = "domain", required = false) String domain,
            @RequestParam(value = "sensitivityLevel", required = false) String sensitivityLevel,
            @RequestParam(value = "limit", defaultValue = "50") Integer limit,
            @RequestParam(value = "offset", defaultValue = "0") Integer offset) {
        return success(checkupServiceClient.listAssets(
                projectId, q, sourceId, domain, sensitivityLevel, limit, offset
        ));
    }

    @GetMapping("/asset/get")
    @Operation(summary = "获得资产详情")
    @PreAuthorize("@ss.hasPermission('checkup:asset:query')")
    public CommonResult<JsonNode> getAsset(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.getAsset(projectId, id));
    }

    private String required(ObjectNode body, String field) {
        String value = body.path(field).asText(null);
        if (!StringUtils.hasText(value)) {
            throw new ServiceException(400, "缺少参数：" + field);
        }
        return value;
    }
}
